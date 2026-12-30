"""Estimate paired differences only over identical declared evaluation units."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

__version__ = "0.1.0"


def num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("expected finite number")
    return float(value)


def integer(value, lo, hi):
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ValueError(f"expected integer between {lo} and {hi}")
    return value


def rows(data, key):
    value = data[key]
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError(f"{key} must be a list of objects")
    return value


def report(ok, summary, details):
    return {"schema_version": 1, "ok": bool(ok), "summary": summary, "details": details}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _finite_float(value):
    parsed = float(value)
    if not math.isfinite(parsed):
        raise ValueError(f"number out of range: {value}")
    return parsed


def _constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


PROJECT = "PairBootWitness"
TAGLINE = "Estimate paired differences only over identical declared evaluation units."


def _cluster_means(deltas, clusters):
    """Give each independent cluster one vote, irrespective of its row count."""
    if not isinstance(clusters, dict) or clusters.keys() != deltas.keys():
        raise ValueError("clusters must map every paired ID exactly once")
    members = {}
    for key, delta in deltas.items():
        name = clusters[key]
        if not isinstance(name, str) or not name.strip():
            raise ValueError("cluster IDs must be nonblank strings")
        members.setdefault(name, []).append(delta)
    if len(members) < 2:
        raise ValueError("need at least two independent clusters")
    return [
        {"id": name, "units": len(group), "mean_delta": math.fsum(v / len(group) for v in group)}
        for name, group in sorted(members.items())
    ]


def analyze(data, base_dir):
    import random

    def mapping(key):
        result = {}
        for r in rows(data, key):
            k = r["id"]
            if not isinstance(k, str) or not k or k in result:
                raise ValueError("duplicate or invalid unit ID")
            result[k] = num(r["value"])
        return result

    a = mapping("before")
    b = mapping("after")
    missing = sorted(a.keys() - b.keys())
    extra = sorted(b.keys() - a.keys())
    if missing or extra:
        return report(
            False,
            {"before": len(a), "after": len(b), "matched": len(a.keys() & b.keys())},
            {"missing_after": missing, "extra_after": extra},
        )
    n = len(a)
    if n < 2:
        raise ValueError("need at least two paired units")
    deltas = {k: b[k] - a[k] for k in sorted(a)}
    if not all(map(math.isfinite, deltas.values())):
        raise ValueError("paired difference exceeds float range")
    cluster_rows = None
    if "clusters" in data:
        cluster_rows = _cluster_means(deltas, data["clusters"])
        d = [row["mean_delta"] for row in cluster_rows]
        n = len(d)
    else:
        d = list(deltas.values())
    draws = integer(data.get("draws", 1000), 100, 10000)
    seed = integer(data.get("seed", 42), 0, 2**63 - 1)
    conf = num(data.get("confidence", 0.95))
    if not 0 < conf < 1 or n * draws > 2000000:
        raise ValueError("invalid confidence or oversized resampling")
    rng = random.Random(seed)
    samples = sorted(math.fsum(d[rng.randrange(n)] / n for _ in range(n)) for _ in range(draws))

    def q(p):
        i = p * (draws - 1)
        j = int(i)
        f = i - j
        return samples[j] * (1 - f) + samples[min(j + 1, draws - 1)] * f

    lo = q((1 - conf) / 2)
    hi = q((1 + conf) / 2)
    mean = math.fsum(v / n for v in d)
    ok = "min_lower" not in data or lo >= num(data["min_lower"])
    summary = {
        "paired_units": len(a),
        "mean_delta": mean,
        "ci_lower": lo,
        "ci_upper": hi,
        "draws": draws,
    }
    details = {"confidence": conf, "seed": seed}
    if cluster_rows is not None:
        summary["clusters"] = n
        details["cluster_means"] = cluster_rows
    return report(ok, summary, details)


def main(argv=None):
    parser = argparse.ArgumentParser(description=TAGLINE)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("input", type=Path, help="UTF-8 JSON input")
    parser.add_argument("--json", action="store_true", help="machine-readable JSON")
    ns = parser.parse_args(argv)
    try:
        data = json.loads(
            ns.input.read_text(encoding="utf-8"),
            object_pairs_hook=_object,
            parse_constant=_constant,
            parse_float=_finite_float,
        )
        if not isinstance(data, dict):
            raise ValueError("input must be JSON object")
        result = analyze(data, ns.input.parent)
        rendered = json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2)
    except (ValueError, KeyError, TypeError, ArithmeticError, OSError, RecursionError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if ns.json:
        print(rendered)
    else:
        print(f"{PROJECT}  |  {'PASS' if result['ok'] else 'REVIEW'}")
        for key, val in result["summary"].items():
            print(f"  {key:<26} {val}")
        print("  use --json for diagnostic details")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
