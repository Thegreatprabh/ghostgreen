# Reproduce the examples

Run these from the root of the GhostGreen clone. Each row pair starts with two tests passing on both versions. The extra test passes on the fix and fails on the rollback. The examples use only standard runtime libraries.

## Python 3.10+

```sh
python ghostgreen.py compare --before examples/python/before.py \
  --after examples/python/after.py --tests examples/python/checks.py \
  --extra-tests examples/python/regression.py --show-names
```

Remove the extra test option to observe exit 1. Both versions agree at 49 and 51. Only the boundary value 50 distinguishes them.

## JavaScript on Node 24+

```sh
python ghostgreen.py compare --before examples/javascript/before.mjs \
  --after examples/javascript/after.mjs --tests examples/javascript/checks.mjs \
  --extra-tests examples/javascript/regression.mjs --markdown
```

A fallback based on truthiness loses zero. The new test asks for the count zero to remain zero.

## TypeScript on Node 24+

```sh
python ghostgreen.py compare --before examples/typescript/before.mts \
  --after examples/typescript/after.mts --tests examples/typescript/checks.mts \
  --extra-tests examples/typescript/regression.mts --json
```

The third case checks overbooking. The example uses erasable types and requires no compilation. Node runs the code without type-checking.
