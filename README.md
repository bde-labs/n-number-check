Check one saved U.S. aircraft registration number for a one-to-five symbol shape, the letters I and O, and a leading zero.

[![Checks](https://github.com/bde-labs/n-number-check/actions/workflows/checks.yml/badge.svg)](https://github.com/bde-labs/n-number-check/actions/workflows/checks.yml)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue)
![Zero dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen)
![MIT](https://img.shields.io/badge/license-MIT-blue)

## Quickstart

```sh
uvx --from git+https://github.com/bde-labs/n-number-check n-number-check samples/clean.txt
pipx install git+https://github.com/bde-labs/n-number-check
python3 -B -m n_number_check samples/clean.txt
```

```text
n-number N10000
```

## What it checks

The checker applies the number shapes in 14 CFR 47.15(b) to one saved mark. It accepts uppercase ASCII letters and digits, with an optional single trailing LF. It checks the prefix, length, shape, prohibited suffix letters and leading zero in that order.

## Scope and non-goals

There is no registry lookup, assignment or expiry check, fees, manufacturer block, special-number reservation check, check digit, case folding, or second mark in the file.

## Contributing

Issues, fixtures, and pull requests are welcome. Run `bash check` to check changes offline.
