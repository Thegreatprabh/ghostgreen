# Runner guide

Use the absolute path to `scripts/run.py` as `GG`. The runner needs Python 3.10+ and Git for repository comparisons. Use Node 24+ for built-in Node tests and erasable TypeScript with explicit imports.

## Select files

- A snapshot contains the explicit files only. Include package markers, fixtures, imported source and package.json with repeated `--include`. Never include credentials. Use paths relative to the repository root.
- Choose modified ordinary files present on both sides. Renames, symlinks, generated bundles, additions, deletions and submodules need a different comparison. If an added helper forms part of a fix, ensure the old snapshot faithfully reflects the old behavior.
- Git mode automatically selects modified tracked Python, JavaScript and TypeScript sources when no source is specified. Inspect the plan first. A plan cannot establish whether a change is semantically valid.
- Check a focused file with `python "$GG" check --source lib.mjs --test lib.test.mjs --extra-test edge.test.mjs --format json`. Run the built-in demo or use compare mode for standalone modules.
- Standalone mode uses `python "$GG" compare --before old.py --after new.py --tests checks.py --extra-tests regression.py`. Import from `target` in Python or `./target.mjs` for .mjs. Keep test extensions consistent.
- Choose `--repeat 3` for an extra replay or `--timeout 30` for a slower local suite. Default is two runs per side and 15 seconds per process. Redirect HTML to a new file if requested.
- Use unique test names. Prefer simple independent tests. Expected failures, skipped tests, unsupported subtest results, and runtime failures are inconclusive. With --head, all supplied paths including tests are read from that commit.

## Projects outside the built-in runners

For pytest, Go, Rust, large dependency trees, custom loaders or unsupported code, use the project's reviewed native test command inside disposable copies if available. Otherwise explain the limitation. Run the unchanged candidate and the same candidate with only the relevant source restored to its old behavior. Keep tests and fixtures identical. Do not reset, stash, clean or overwrite the user's files. Confirm equal test identities and a stable assertion on at least two runs per side. Record the exact command and describe this as a manual comparison. Use an isolated environment for unfamiliar code.

## Example of a useful regression

For a fixed inclusive shipping threshold of 50, compare 49, 50 and 51. If tests cover only 49 and 51, both versions can pass. A focused check at 50 can distinguish the old strict comparison from the fixed inclusive one. Confirm the boundary from the requirement first.
