# How the comparison works

The motivating question is narrow. Given a claimed fix and one fixed set of tests, which tests notice if the old source returns?

1. Read the candidate files once and capture the selected source from a Git base or explicit module.
2. Define one or more rollbacks. In block mode a line comparison identifies contiguous edits. Each variant restores exactly one old block, leaving the other edits in place.
3. Copy the selected inputs to a fresh temporary folder for every process. Keep test bytes unchanged within a suite.
4. Require a stable, passing candidate. Compare the complete sorted test IDs and the IDs of failing assertions on repeated runs.
5. Classify each rollback. If a proposed test file was supplied, repeat the procedure with that file added and count the new failures.
6. Emit the same evidence as text, Markdown, JSON or HTML. Suppress raw worker output and hide test identities unless requested.

## Interpreting the evidence

A detected rollback means a test produced a repeatable assertion failure. Inspect the failed assertion to establish relevance. Stability is evaluated by ID, so two unrelated assertions inside the same test can look identical. Include one explicit behavior per test where practical.

A surviving rollback may be a test gap, a behavior-preserving refactor, a redundant safeguard or a change masked by another edit. A result by itself never justifies deleting code. Compare the whole fix first, then isolate smaller units.

Empty, skipped, unstable, missing, duplicate, unsupported or changed test sets are inconclusive. The built-in adapters prefer an inconclusive report over treating a process failure as successful detection. A failure raised by the application where an exception is the expected behavior should be asserted explicitly in the test.

## Extending the runner

The package lives in `skills/ghostgreen/scripts/ghostgreen`. The CLI, agent and wheel use that same implementation. Keep new adapters separate from snapshot construction and reporting. An adapter must return the observed test IDs and failing assertion IDs or an explicit problem. Add fixtures for a passing candidate, a valid rollback, a crash, a skip, and changed discovery.
