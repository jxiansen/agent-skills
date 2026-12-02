#!/usr/bin/env python3
"""Group price statistics for market research.

Stdlib only. Reads a CSV, groups by one or more columns, optionally bins a
numeric column, and reports n / min / Q1 / median / Q3 / max / mean / sd / CV.

Examples:
    python market_stats.py sample.csv --group variant --value price_cny
    python market_stats.py sample.csv --group variant --bin usage_km=0,10000,20000,inf
    python market_stats.py sample.csv --filter variant=公路版 --format json
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from collections import OrderedDict
from typing import Any

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")


def parse_number(value: str) -> float | None:
    """Parse a price/usage cell. Supports 1,234 / ¥1234 / 1.2万."""
    if value is None:
        return None
    text = str(value).strip().replace(",", "").replace("¥", "").replace("￥", "")
    text = text.replace("元", "").replace(" ", "")
    if not text:
        return None
    multiplier = 1.0
    if text.endswith("万"):
        multiplier = 10000.0
        text = text[:-1]
    elif text.lower().endswith("w"):
        multiplier = 10000.0
        text = text[:-1]
    try:
        return float(text) * multiplier
    except ValueError:
        return None


def quantile(values: list[float], p: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    index = (len(ordered) - 1) * p
    low = math.floor(index)
    high = math.ceil(index)
    if low == high:
        return ordered[low]
    return ordered[low] + (ordered[high] - ordered[low]) * (index - low)


def describe(values: list[float]) -> dict[str, Any]:
    n = len(values)
    if n == 0:
        return {"n": 0}
    mean = sum(values) / n
    if n > 1:
        variance = sum((v - mean) ** 2 for v in values) / (n - 1)
        sd = math.sqrt(variance)
        cv = sd / mean if mean else None
    else:
        sd = None
        cv = None
    return {
        "n": n,
        "min": min(values),
        "q1": quantile(values, 0.25),
        "median": quantile(values, 0.50),
        "q3": quantile(values, 0.75),
        "max": max(values),
        "mean": mean,
        "sd": sd,
        "cv": cv,
    }


def parse_breaks(text: str) -> list[float]:
    breaks: list[float] = []
    for part in text.split(","):
        part = part.strip().lower()
        if part in {"inf", "infinity", "+inf"}:
            breaks.append(math.inf)
        else:
            breaks.append(float(part))
    if len(breaks) < 2:
        raise argparse.ArgumentTypeError("--bin needs at least two breaks")
    if any(a >= b for a, b in zip(breaks, breaks[1:])):
        raise argparse.ArgumentTypeError("--bin breaks must be strictly increasing")
    return breaks


def band_label(low: float, high: float) -> str:
    def num(v: float) -> str:
        return f"{v:g}"

    if math.isinf(high):
        return f"≥{num(low)}"
    return f"{num(low)}–{num(high)}"


def assign_band(value: float | None, breaks: list[float]) -> str:
    if value is None:
        return "未知"
    # A value on a boundary belongs to the lower band: 2万 goes into 1–2万,
    # not into "≥2万". This matches how people read the labels.
    for low, high in zip(breaks, breaks[1:]):
        if low <= value <= high:
            return band_label(low, high)
    if value == breaks[-1]:
        return band_label(breaks[-2], breaks[-1])
    return "未知"


def format_cell(value: Any, decimals: int, is_cv: bool = False) -> str:
    if value is None:
        return "—"
    if is_cv:
        return f"{value:.3f}"
    if decimals == 0:
        return f"{value:,.0f}"
    return f"{value:,.{decimals}f}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Group price statistics for market research.")
    parser.add_argument("csv", help="input CSV path")
    parser.add_argument("--value", default="price_cny", help="numeric value column (default: price_cny)")
    parser.add_argument("--group", default="", help="comma-separated grouping columns, e.g. variant,condition")
    parser.add_argument("--filter", action="append", default=[], metavar="COL=VALUE", help="keep rows where COL equals VALUE; repeatable")
    parser.add_argument("--bin", action="append", default=[], metavar="COL=B1,B2,...", help="add a band column from numeric breaks; repeatable")
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown")
    parser.add_argument("--decimals", type=int, default=0, help="decimals for price columns (default: 0)")
    args = parser.parse_args(argv)

    group_cols = [c.strip() for c in args.group.split(",") if c.strip()]
    bins: list[tuple[str, list[float]]] = []
    for spec in args.bin:
        if "=" not in spec:
            parser.error(f"--bin expects COL=BR1,BR2,...; got {spec!r}")
        col, breaks_text = spec.split("=", 1)
        bins.append((col.strip(), parse_breaks(breaks_text)))

    filters: dict[str, str] = {}
    for spec in args.filter:
        if "=" not in spec:
            parser.error(f"--filter expects COL=VALUE; got {spec!r}")
        col, value = spec.split("=", 1)
        filters[col.strip()] = value.strip()

    with open(args.csv, "r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            print("CSV has no header", file=sys.stderr)
            return 1
        headers = [h.strip() for h in reader.fieldnames]
        rows = list(reader)

    required = {args.value, *group_cols, *filters, *(c for c, _ in bins)}
    missing = sorted(required - set(headers))
    if missing:
        print(f"Missing columns: {', '.join(missing)}", file=sys.stderr)
        print(f"Available: {', '.join(headers)}", file=sys.stderr)
        return 1

    used = 0
    skipped = 0
    groups: OrderedDict[tuple[str, ...], list[float]] = OrderedDict()
    for row in rows:
        if any(str(row.get(col, "")).strip() != value for col, value in filters.items()):
            continue
        value = parse_number(row.get(args.value, ""))
        if value is None:
            skipped += 1
            continue
        keys = [str(row.get(col, "")).strip() or "未知" for col in group_cols]
        for col, breaks in bins:
            keys.append(assign_band(parse_number(row.get(col, "")), breaks))
        groups.setdefault(tuple(keys), []).append(value)
        used += 1

    labels = group_cols + [f"{col}_band" for col, _ in bins]
    band_orders: dict[str, list[str]] = {}
    for col, breaks in bins:
        band_orders[f"{col}_band"] = [band_label(a, b) for a, b in zip(breaks, breaks[1:])] + ["未知"]

    result: list[dict[str, Any]] = []
    for keys, values in groups.items():
        entry: dict[str, Any] = dict(zip(labels, keys))
        entry.update(describe(values))
        result.append(entry)

    def sort_key(entry: dict[str, Any]) -> tuple[Any, ...]:
        key: list[Any] = []
        for col in labels:
            value = entry.get(col, "")
            if col in band_orders:
                order = band_orders[col]
                key.append(order.index(value) if value in order else len(order))
            else:
                key.append(str(value))
        return tuple(key)

    result.sort(key=sort_key)
    print(f"rows={len(rows)} used={used} skipped={skipped}", file=sys.stderr)

    if args.format == "json":
        print(json.dumps({"meta": {"rows": len(rows), "used": used, "skipped": skipped, "value": args.value}, "groups": result}, ensure_ascii=False, indent=2))
        return 0

    header = labels + ["n", "min", "q1", "median", "q3", "max", "mean", "sd", "cv"]
    print("| " + " | ".join(header) + " |")
    print("| " + " | ".join(["---"] * len(header)) + " |")
    for entry in result:
        cells = [str(entry.get(col, "")) for col in labels]
        cells += [
            str(entry["n"]),
            format_cell(entry.get("min"), args.decimals),
            format_cell(entry.get("q1"), args.decimals),
            format_cell(entry.get("median"), args.decimals),
            format_cell(entry.get("q3"), args.decimals),
            format_cell(entry.get("max"), args.decimals),
            format_cell(entry.get("mean"), args.decimals),
            format_cell(entry.get("sd"), args.decimals),
            format_cell(entry.get("cv"), 0, is_cv=True),
        ]
        print("| " + " | ".join(cells) + " |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
