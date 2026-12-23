# GitHub Actions

The root [composite action](../action.yml) runs the same Git checks and writes a Markdown job summary. Use it in a trusted project with reviewed code. The command executes the selected tests, so avoid elevated tokens, secrets, privileged runners and the pull_request_target event.

For a first experiment, use a manual run in a repository whose last commit changes an existing Python file. Adjust the two file paths. Pin the GhostGreen action to the full Git commit you have reviewed before deploying it to shared automation.

```yaml
name: Review a trusted fix
on: workflow_dispatch
permissions:
  contents: read
jobs:
  check:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@d23441a48e516b6c34aea4fa41551a30e30af803
        with:
          fetch-depth: 0
          persist-credentials: false
      - uses: actions/setup-python@ece7cb06caefa5fff74198d8649806c4678c61a1
        with:
          python-version: '3.12'
      - uses: Thegreatprabh/ghostgreen@main
        id: ghostgreen
        with:
          base: HEAD^
          head: HEAD
          sources: shipping.py
          tests: tests/test_shipping.py
          scope: all
```

Use one path per line for the `sources`, `tests`, `extra-tests` and `include` inputs. Supply Node 24+ for node:test. Both commits must exist in the checkout. For multi-commit fixes supply the base before the entire patch.

The step output `verdict` is `detected`, `still-green` or `inconclusive`. The latter two fail the step. No pull request comment is posted. The project's own workflow tests the runner and creates an example summary.
