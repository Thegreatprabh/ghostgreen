"""Read a narrow, immutable snapshot. Never check out or reset the user's tree."""
from difflib import SequenceMatcher
from pathlib import Path, PurePosixPath
import os
import re
import subprocess
import unicodedata

from .model import Plan, Unclear, Variant


LIMIT = 4 * 1024 * 1024
MAX_TOTAL = LIMIT * 8
NODE = {".js", ".mjs", ".cjs", ".ts", ".mts", ".cts"}
SUPPORTED = NODE | {".py"}
BLOCKED = {".git", ".hg", ".ssh", ".aws", ".npmrc", ".pypirc", ".netrc", ".git-credentials"}


def validate_path(name):
    parts = name.split("/")
    if (not name or any(p in ("", ".", "..") for p in parts) or "\\" in name
            or ":" in name or any(unicodedata.category(c).startswith("C") for c in name)
            or any(p.lower() in BLOCKED or p.lower().startswith(".env") for p in parts)
            or any(p.endswith((" ", ".")) for p in parts)):
        raise Unclear("Use ordinary repository-relative paths without secrets or traversal.")
    return name


def read_file(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > LIMIT:
        raise Unclear("Expected a regular file no larger than 4 MiB.")
    data = path.read_bytes()
    if len(data) > LIMIT:
        raise Unclear("A file exceeded the size limit.")
    return data


def language(tests):
    suffixes = {PurePosixPath(t).suffix for t in tests}
    if suffixes == {".py"}:
        return "unittest"
    if suffixes and suffixes <= NODE:
        return "node:test"
    raise Unclear("Select Python unittest files or Node test files, one runtime at a time.")


def validate_files(files):
    if len(files) > 512 or sum(map(len, files.values())) > MAX_TOTAL:
        raise Unclear("Narrow the snapshot to 512 files and 32 MiB or less.")
    names = set()
    for name in files:
        validate_path(name)
        key = unicodedata.normalize("NFC", name).casefold()
        if key in names:
            raise Unclear("Snapshot contains paths that differ only by case or normalization.")
        names.add(key)


def pair(old, new, tests, extra=None, suffix=".py", test_suffix=None):
    if old == new:
        raise Unclear("Both source files are identical.")
    if suffix not in SUPPORTED:
        raise Unclear("Use a Python, JavaScript or TypeScript source file.")
    target = "target" + suffix
    ext = test_suffix or suffix
    main = "test_main" + ext
    files = {target: new, main: tests}
    added = ()
    if extra is not None:
        added = ("test_extra" + ext,)
        files[added[0]] = extra
    validate_files(files)
    return Plan(files, (main,), added, (Variant(target, {target: old}),), language((main,)))


def git(*args):
    try:
        proc = subprocess.run(["git", "--no-pager", "--literal-pathspecs", *args],
                              stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, timeout=20, check=False,
                              env={**os.environ, "GIT_OPTIONAL_LOCKS": "0",
                                   "GIT_NO_LAZY_FETCH": "1"})
    except (OSError, subprocess.TimeoutExpired):
        raise Unclear("Git was unavailable or timed out.") from None
    if proc.returncode:
        raise Unclear("Git could not read the requested revision or file. Check paths and history.")
    return proc.stdout


def revision(ref):
    if not ref or ref.startswith("-"):
        raise Unclear("Invalid Git revision.")
    sha = git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}").strip()
    if not re.fullmatch(rb"[0-9a-f]{40,64}", sha):
        raise Unclear("Expected a commit reference.")
    return sha.decode()


def snapshot_file(ref, name):
    validate_path(name)
    if ref is None:
        path = Path(name)
        if any(p.is_symlink() for p in path.parents):
            raise Unclear("A snapshot path uses a symbolic link.")
        return read_file(path)
    entry = git("ls-tree", "-z", ref, "--", name)
    header, _, actual = entry.partition(b"\t")
    if (not header.startswith((b"100644 blob ", b"100755 blob "))
            or actual != os.fsencode(name) + b"\0"):
        raise Unclear("A file is absent, a symlink or not a regular file in a revision.")
    blob = header.split()[2].decode()
    if int(git("cat-file", "-s", blob)) > LIMIT:
        raise Unclear("A Git blob exceeded 4 MiB.")
    return git("cat-file", "blob", blob)


def auto_sources(base, head, omit):
    revs = [base, head] if head else [base]
    paths = git("diff", "--no-ext-diff", "--no-textconv", "--no-renames",
                "--name-only", "-z", "--diff-filter=M", *revs, "--")
    for raw in paths.split(b"\0"):
        if not raw:
            continue
        name = os.fsdecode(raw)
        p = PurePosixPath(name)
        if (name in omit or p.suffix not in SUPPORTED or
                set(p.parts) & {"test", "tests", "__tests__", "node_modules", "vendor"} or
                p.stem.startswith("test_") or p.stem.endswith(("_test", ".test", ".spec"))):
            continue
        yield validate_path(name)


def blocks(name, old, new):
    if b"\0" in old + new or max(len(old), len(new)) > 256 * 1024:
        raise Unclear("Block mode needs text files of at most 256 KiB.")
    a, b = old.splitlines(keepends=True), new.splitlines(keepends=True)
    if max(len(a), len(b)) > 5000:
        raise Unclear("Block mode is limited to 5,000 lines per file.")
    for tag, i, j, k, end in SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag != "equal":
            label = f"{name} · L{k+1}" if end > k else f"{name} · after L{k}"
            yield Variant(label, {name: b"".join(b[:k] + a[i:j] + b[end:])})


def from_git(base, head, sources, tests, extra, includes, scope, maximum):
    if git("rev-parse", "--show-prefix").strip():
        raise Unclear("Run from the repository root.")
    base = revision(base)
    head = None if head == "WORKTREE" else revision(head)
    notes = []
    if not sources:
        sources = list(auto_sources(base, head, set(tests + extra + includes)))
        notes.append("Auto-selection covers modified tracked source files only. Review the plan.")
    if not sources:
        raise Unclear("No modified source files found. Choose --base or specify --source.")
    names = list(sources) + list(tests) + list(extra) + list(includes)
    if len(set(names)) != len(names):
        raise Unclear("Source, test and include paths must be distinct.")
    if len(names) > 512 or len(sources) > 64:
        raise Unclear("Limit the review to 64 source files and 512 files overall.")
    files, before = {}, {}
    total = 0
    for name in names:
        files[name] = snapshot_file(head, name)
        total += len(files[name])
        if total > MAX_TOTAL:
            raise Unclear("Snapshot exceeds 32 MiB.")
    validate_files(files)
    variants = []
    for name in sources:
        old = snapshot_file(base, name)
        total += len(old)
        if total > MAX_TOTAL * 2:
            raise Unclear("Combined snapshot exceeds 64 MiB.")
        if old == files[name]:
            raise Unclear("A selected source is identical in both versions.")
        before[name] = old
        if scope == "file":
            variants.append(Variant(name, {name: old}))
        elif scope == "block":
            for choice in blocks(name, old, files[name]):
                variants.append(choice)
                if len(variants) > maximum:
                    raise Unclear("Too many blocks. Narrow --source or increase --max-variants.")
    if scope == "all":
        variants.append(Variant(", ".join(sources), before))
    if not variants or len(variants) > maximum:
        raise Unclear("No variants or too many. Check --scope and --max-variants.")
    return Plan(files, tuple(tests), tuple(extra), tuple(variants),
                language(tests + extra) if tests else "plan", tuple(notes))
