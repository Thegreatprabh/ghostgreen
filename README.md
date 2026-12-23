# GhostGreen

**Would your tests fail if the bug came back?**

[![MIT license](https://img.shields.io/badge/license-MIT-b1fb82?style=flat-square)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-96c5ff?style=flat-square)](docs/cli.md)
[![Node.js 24+](https://img.shields.io/badge/Node.js-24%2B-b1fb82?style=flat-square)](examples/javascript)
[![Agent skill](https://img.shields.io/badge/Agent_Skill-SKILL.md-ffd077?style=flat-square)](skills/ghostgreen/SKILL.md)

![GhostGreen replays a fix that hides a sample token. Three tests miss the rollback until a new assertion catches it.](skills/ghostgreen/assets/GhostGreen.gif)

GhostGreen runs the same tests against a fix and a temporary copy with that fix removed. It shows exactly which assertions notice the difference. Use it to review a pull request, check an AI-generated patch or write a regression test you can trust.

[Run the demo](#try-it-in-30-seconds) · [Use the skill](#use-the-agent-skill) · [Review a change](#review-a-change) · [GitHub Actions](docs/actions.md) · [CLI reference](docs/cli.md)

## Try it in 30 seconds

With Git and Python 3.10 or newer, clone the source and run the example. No API key, account or third-party Python runtime package is required.

```sh
git clone https://github.com/Thegreatprabh/ghostgreen.git
cd ghostgreen
python ghostgreen.py demo
```

The demo uses a fake token. The original tests check the event label, field name and line count. They all pass when the token reappears in the log. Add one assertion that checks whether the token is hidden and run both versions again.

| Suite | With fix | Without fix | Result |
| --- | ---: | ---: | --- |
| Existing | 3/3 | 3/3 | Still green |
| With the proposed test | 4/4 | 3/4 | Detected |

The new test is the only one that fails on rollback. Run `python ghostgreen.py demo --show-names` to see its identity.

## Use the agent skill

The [self-contained skill](skills/ghostgreen/SKILL.md) includes the runner, the animation, a review procedure and instructions for handling inconclusive results. Copy the whole folder into your compatible agent's skills directory. For a personal Codex installation on macOS or Linux, run this from the clone.

```sh
mkdir -p "$HOME/.agents/skills"
cp -R skills/ghostgreen "$HOME/.agents/skills/"
```

If you already have a folder named `ghostgreen`, review it before copying. In a session with the skill enabled, ask the agent a concrete question.

> Use $ghostgreen to check my shipping fix. Orders of exactly $50 qualify for free shipping. If the tests miss that boundary, add a regression test, replay both versions and show me the evidence.

The agent chooses the behavior to check and can write a test. The CLI performs the comparison. The runner also works independently of any agent.

## Review a change

Install the command from this clone in a Python virtual environment.

```sh
python -m pip install .
ghostgreen --version
```

In the project under review, preview the uncommitted changes and choose the smallest meaningful rollback. Substitute the actual paths from your repository.

```sh
ghostgreen plan --base HEAD
ghostgreen check --source src/shipping.py --test tests/test_shipping.py
```

For a pull request, compare two explicit commits. Test files stay on the candidate version. Repeat `--include` for helpers, package markers and fixtures.

```sh
ghostgreen check --base "$(git merge-base origin/main HEAD)" --head HEAD \
  --source src/shipping.py --include src/__init__.py \
  --test tests/test_shipping.py --scope block --markdown
```

**Try the included examples** with no repository setup beyond this clone.

| Example | What the existing tests miss | Runner |
| --- | --- | --- |
| [Shipping](examples/python) | Exactly 50 counts toward free shipping | Python unittest |
| [Display count](examples/javascript) | Zero is a valid count | Node 24+ node:test |
| [Availability](examples/typescript) | Overbooking should display zero seats | Node 24+ with erasable TypeScript |

```sh
python ghostgreen.py compare --before examples/python/before.py \
  --after examples/python/after.py --tests examples/python/checks.py \
  --extra-tests examples/python/regression.py --show-names
```

See [all three runnable commands](docs/examples.md).

## Read the result

| Exit | Verdict | What to do |
| ---: | --- | --- |
| 0 | **Detected** | Inspect the failing assertion. Does it check the promised behavior? |
| 1 | **Still green** | Look for a missing test, an equivalent change or a second guard. |
| 2 | **Inconclusive** | Check imports, test identities, skips, flaky outcomes or timeouts. |

Each side runs twice by default. A crash does not count as a successful detection. The report lists passing tests over total tests. With extra tests, the final suite determines the result for each rollback. Any inconclusive comparison takes priority.

## Share the evidence

```sh
python ghostgreen.py demo --markdown
python ghostgreen.py demo --json
python ghostgreen.py demo --html > ghostgreen-report.html
```

Reports omit raw logs and test identities by default. Review filenames before sharing. HTML reports are self-contained and work offline. The [composite action](action.yml) writes a job summary using read-only repository access.

## Scope and trust

GhostGreen reads selected files into fresh temporary directories. It never resets, stashes or checks out your changes. Only the selected sources, tests and explicitly included files enter each snapshot. Repository mode targets modified files present on both sides. Block mode uses contiguous line edits, so partial rollbacks can be invalid.

**Run only code you trust.** Tests execute with your OS permissions. Temporary directories do not isolate network access, local files or subprocesses. Use a disposable environment without credentials for unfamiliar code. Read the [security guidance](SECURITY.md) before automation.

This method samples a particular rollback. It cannot prove that the entire patch is correct or catch every intermittent failure. The [design notes](docs/design.md) explain the evidence and its limits.

## Contribute

A small fixture that exposes a misleading verdict is especially useful. See [CONTRIBUTING.md](CONTRIBUTING.md) and the [MIT license](LICENSE). If GhostGreen helped you catch a missing test, consider starring the project or sharing a synthetic example.
