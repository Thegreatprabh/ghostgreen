# CLI reference

Run `python ghostgreen.py` from the clone, `python /path/to/skills/ghostgreen/scripts/run.py` from an installed skill, or `ghostgreen` after installation. All three launch the same package.

| Command | Purpose |
| --- | --- |
| `demo` | Replay the included audit log example. |
| `compare` | Compare independent files without a Git repository. |
| `plan` | List selected files and rollbacks. No tests run. |
| `check` | Check uncommitted edits or two Git commits from the repository root. |

## Standalone modules

Supply `--before`, `--after` and `--tests`. Optionally pass `--extra-tests` to verify a new test file. The two sources need the same extension. Test extensions must match one another. Name the module `target` in imports, for example `from target import ships_free` or `import {displayCount} from './target.mjs'`. Use self-contained modules with explicit file extensions for Node. The original `--demo` and standalone `--before` forms remain available.

## Repository mode

| Option | Default | Behavior |
| --- | --- | --- |
| `--base REF` | HEAD | Commit supplying old source. |
| `--head REF` | WORKTREE | Read the candidate files from disk or specify a commit for all files. |
| `--source FILE` | Auto | Repeat for each production file that should roll back. |
| `--test FILE` | Required for check | A candidate test file. Repeat for more. |
| `--extra-test FILE` | None | Add to the second suite only. Repeat for more. |
| `--include FILE` | None | Additional files held fixed in every snapshot. |
| `--scope MODE` | all | Use all sources together, one file at a time, or one block at a time. Values are `all`, `file` and `block`. |
| `--max-variants N` | 12 | Cap rollback count. Range 1–64. Exceeding the cap stops the run. |

Automatic source selection looks for modified tracked .py, .js, .mjs, .cjs, .ts, .mts and .cts files. It skips common test names and directories. Always inspect the plan. Additions, deletions, renames and untracked sources require a different comparison. Untracked tests and support files work with explicit paths in WORKTREE mode.

Pass individual files relative to the repository root. Use a single test runtime. Only selected files are copied. Specify package markers, package.json, test data and local dependencies as needed. The snapshot has no .git folder or automatic dependency installation. Each regular file must fit in 4 MiB. Candidate snapshots are capped at 512 files, 32 MiB and 64 sources. Block mode accepts text up to 256 KiB and 5,000 lines per source.

## Reporting and replay

`--repeat N` accepts 2–5 runs per side. The default is 2. `--timeout N` is a per-process limit from 0.1 to 300 seconds, default 15. The candidate baseline is shared across rollback variants in each suite. With 4 blocks, 2 repeats and 2 suites, budget for 20 worker runs.

Choose `--format text|json|markdown|html` or the shorter `--json`, `--markdown`, `--html`. Plan supports text or JSON only. Controlled comparison failures return a report and exit 2. Malformed command-line options produce argparse usage text on stderr. Successful plan runs exit 0.

JSON schema version 1 includes `schema`, `version`, `engine`, `repeats`, `exit_code`, `error`, `notes` and `rows`. Each row includes `change`, `suite`, `status`, `total`, `failed_on_rollback`, `added_failures` and `reason`. Inconclusive rollback counts are null. `--show-names` adds failing IDs under `tests` and `added_tests`. Keep these identifiers private when they contain sensitive input.

## Troubleshooting

- **No runnable tests**. Use unittest.TestCase or node:test, with a unique name per file. Pytest-only functions and custom runners are outside the built-in adapters.
- **Import or runtime error**. Review the command in a trusted development environment, then add missing files with `--include`. Raw exceptions stay out of public reports.
- **No sources**. Compare against the pre-fix commit. If HEAD already contains the fix, specify `--base HEAD^ --head HEAD`.
- **Invalid partial rollback**. Compare related edits together with `--scope all`.
- **Different test sets**. Keep test names and discovery independent of the implementation.
