**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/PairBootWitness/actions/workflows/ci.yml)

<img src="assets/banner.svg" alt="PairBootWitness · Give each site one vote" width="100%">

**Pair measurements by ID and bootstrap by site when several plots share the same field conditions.**

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

## One-minute demo

Two plots share a northern site and one belongs to a southern site. Treating the three plots as independent gives the north twice the weight. Give each site one vote with `clusters`.

From the checkout with Python 3.11 or later

```bash
python pairbootwitness.py examples/sites.json --json
```

[Input](examples/sites.json) → [Full report](examples/sites.report.json) · `REVIEW` · exit `1`.

<img src="assets/concept.svg" alt="North averages +4 and south −2. Their equally weighted mean is +1, with a 95% interval from −2 to +4." width="100%">

> Inspect the lower bound before claiming an improvement. It falls below zero with only two independent sites.

<details>
<summary>Inspect the JSON example</summary>

Reported `summary`

```json
{"paired_units":3,"mean_delta":1.0,"ci_lower":-2.0,"ci_upper":4.0,"draws":500,"clusters":2}
```

</details>

## What changes when sites have different sizes?

Supply a `clusters` object mapping every paired ID to a nonblank site ID. The two lists must first match exactly. For each site the tool averages `after − before`, then draws as many site means with replacement as there are sites. At least two sites are required. The point estimate and interval both target the **equally weighted mean of site means**.

In `details.cluster_means` the north averages 4 and the south −2. The site estimate is 1, while the sample estimate without `clusters` is 2. The lower endpoint −2 falls below `min_lower: 0`. This tiny example illustrates weighting only. Dependence between sites would still invalidate the independence assumption.

## Why PairBootWitness?

- Reordering breaks positional joins.
- One sample lacks a partner.
- Independent resampling loses the pairing.

## How it works

Independent bootstrap can erase shared-unit structure. Join by unique sample IDs, reject incomplete pairing, and resample paired differences with a seeded generator.

## Quick start

Run the script directly from the checkout with **Python 3.11+**. The runtime uses only the standard library.

```bash
python pairbootwitness.py examples/clean.json
python -m pip install .
pairbootwitness examples/clean.json --json
```

The next command intentionally exits with code 1. Inspect the report to see why the example needs review.

```bash
pairbootwitness examples/flagged.json
```

<img src="assets/demo.svg" alt="PairBootWitness terminal runs, clean.json exits 0 and flagged.json exits 1" width="100%">

## Integration

### A single change that triggers review

Modify the passing example in memory. The original file stays intact.

```python
import json
from pathlib import Path
from pairbootwitness import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["min_lower"] = 1.5
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

Expected summary

```json
{
  "paired_units": 2,
  "mean_delta": 1.0,
  "ci_lower": 1.0,
  "ci_upper": 1.0,
  "draws": 200
}
```

### CI check

After installation, use a passing fixture for the job and save the JSON for inspection. Replace the path with your input to enforce the same check.

```bash
pairbootwitness examples/clean.json --json > report.json
```

## Input and output

before, after: arrays of id, value; draws [100,10000], seed nonnegative integer, confidence (0,1). Optional min_lower bound. Up to 2 million resampled values.

The table describes [clean.json](examples/clean.json) and [flagged.json](examples/flagged.json). Counts in parentheses give collection sizes. A dash marks an omitted field.

| Input field | clean | flagged |
| --- | --- | --- |
| `before` | array (2) | array (2) |
| `after` | array (2) | array (1) |
| `draws` | `200` | `200` |
| `min_lower` | `0.9` | — |

The report contains `schema_version`, a boolean `ok`, measures in `summary` and supporting evidence in `details`.

| Summary field | clean | flagged |
| --- | --- | --- |
| `paired_units` | `2` | — |
| `mean_delta` | `1.0` | — |
| `ci_lower` | `1.0` | — |
| `ci_upper` | `1.0` | — |
| `draws` | `200` | — |
| `before` | — | `2` |
| `after` | — | `1` |
| `matched` | — | `1` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## CLI reference

```text
pairbootwitness [-h] [--version] [--json] input
```

Use `--json` for structured output, `--version` for the installed version and `-h` for help.

| Exit | Meaning |
| ---: | --- |
| 0 | The input passed the configured check. |
| 1 | A valid input needs review. Inspect `details`. |
| 2 | Usage or input error. Read stderr before retrying. |

## Scope and limits

Percentile intervals assume independent, exchangeable resampling units (paired samples or site means). The result does not establish causality.

## Related projects

[scipy](https://github.com/scipy/scipy). SciPy offers general paired bootstrap. This tool validates sample identity and completeness before a small deterministic percentile bootstrap.

## Development

<img src="assets/badges.svg" alt="Python 3.11+, standard library, v0.1.0, 0BSD" width="490">

The [workflow](.github/workflows/ci.yml) checks Python 3.11 and 3.12 on Linux, Windows and macOS. In a fresh environment, run these commands from the repository root in Bash.

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[Tests](tests/) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## License

[Zero-Clause BSD (0BSD)](LICENSE)
