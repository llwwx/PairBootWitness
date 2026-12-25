# PairBootWitness

**Estimate paired differences only over identical declared evaluation units.**

![Actual fixture results](assets/demo.svg)

[中文说明](README.zh-CN.md) · [Input examples](examples/) · [Tests](tests/) · [License](LICENSE)

## Why

Independent bootstrap can erase shared-unit structure. Join by unique sample IDs, reject incomplete pairing, and resample paired differences with a seeded generator.

## Quick start

Python 3.11+, no runtime dependencies, GPU, API keys, or network calls.

```bash
python -m pip install .
pairbootwitness examples/clean.json
pairbootwitness examples/flagged.json --json
```

Or run without installing: `python pairbootwitness.py examples/clean.json`.

## Input contract

before, after: arrays of id, value; draws [100,10000], seed nonnegative integer, confidence (0,1). Optional min_lower bound. Up to 2 million resampled values. See [clean](examples/clean.json) and [flagged](examples/flagged.json).
The analysis API returns a JSON-serializable report with `schema_version`, `ok`, `summary`, and `details`.

```python
import json
from pathlib import Path
from pairbootwitness import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["summary"])
```

## Real outputs (synthetic inputs)

### Clean fixture

```text
paired_units: 2
mean_delta: 1.0
ci_lower: 1.0
ci_upper: 1.0
draws: 200
exit: 0
```
### Flagged fixture

```text
before: 2
after: 1
matched: 1
exit: 1
```


Exit codes: **0** means policy passed, **1** means valid input flagged a policy failure, **2** means invalid input.
Use `--json` for automation; reports are also committed in `examples/`.

## Related projects

[scipy](https://github.com/scipy/scipy). SciPy offers general paired bootstrap. This tool validates sample identity and completeness before a small deterministic percentile bootstrap.

## Limits

Percentile interval assumes independent exchangeable paired units; it is not a cluster bootstrap, nor evidence of a causal effect.

## Development

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

The workflow tests Linux, Windows, and macOS after installing a built wheel. See [CONTRIBUTING](CONTRIBUTING.md).
No remote services or physical devices are required. Licensed 0BSD.
