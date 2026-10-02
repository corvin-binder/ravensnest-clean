#!/usr/bin/env python3
"""Export and check the daily tracking tables in content/tracking/daily/.

Reads the ``## Metrics`` and ``## Flags`` markdown tables out of every
``daily/YYYY.md`` file, joins them on date, and writes CSVs. Also validates the
data and reports pairwise correlations.

    python3 .claude/tools/tracking_export.py             # write CSVs
    python3 .claude/tools/tracking_export.py --validate  # checks only, no write
    python3 .claude/tools/tracking_export.py --report    # coverage + correlations

Standard library only — no install step.
"""

from __future__ import annotations

import argparse
import csv
import math
import re
import sys
from datetime import date, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DAILY_DIR = REPO / "content" / "tracking" / "daily"
EXPORT_DIR = REPO / "content" / "tracking" / "_export"

BLANK = "-"
SRC_VALUES = {"chk", "txt", "mix"}
RATING_MIN, RATING_MAX = 1, 5
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

# Metrics columns that are quantities rather than 1-5 ratings: name -> (min, max).
# Validated against their own range and excluded from the rating checks. Add a row
# here when the schema gains another quantity column (hours, counts, litres).
QUANTITY_COLUMNS = {
    "slp_h": (0, 24),
}


# --------------------------------------------------------------------------
# parsing


def parse_table(lines, start):
    """Parse a markdown table starting at ``start``. Returns (header, rows, end)."""
    header = [c.strip() for c in lines[start].strip().strip("|").split("|")]
    rows = []
    i = start + 2  # skip the |---|---| separator
    while i < len(lines) and lines[i].lstrip().startswith("|"):
        cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
        if len(cells) != len(header):
            raise ValueError(
                f"row has {len(cells)} cells, header has {len(header)}: {lines[i].strip()[:80]}"
            )
        rows.append(dict(zip(header, cells)))
        i += 1
    return header, rows, i


def parse_file(path):
    """Return {'Metrics': (header, rows), 'Flags': (header, rows)} for one year file."""
    lines = path.read_text(encoding="utf-8").splitlines()
    tables = {}
    section = None
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if line.startswith("## "):
            section = line[3:].strip()
        elif line.startswith("|") and section in ("Metrics", "Flags"):
            if section in tables:
                raise ValueError(f"{path.name}: duplicate '## {section}' table")
            header, rows, i = parse_table(lines, i)
            tables[section] = (header, rows)
            continue
        i += 1
    missing = {"Metrics", "Flags"} - set(tables)
    if missing:
        raise ValueError(f"{path.name}: no {'/'.join(sorted(missing))} table found")
    return tables


def load():
    """Load every year file. Returns (metrics_header, metrics, flags_header, flags)."""
    files = sorted(DAILY_DIR.glob("[0-9][0-9][0-9][0-9].md"))
    if not files:
        sys.exit(f"no daily tracking files in {DAILY_DIR}")

    m_header = f_header = None
    metrics, flags = [], []
    for path in files:
        try:
            tables = parse_file(path)
        except ValueError as exc:
            sys.exit(f"parse error: {exc}")
        mh, mrows = tables["Metrics"]
        fh, frows = tables["Flags"]
        if m_header is None:
            m_header, f_header = mh, fh
        else:
            # Columns are appended over time; older files may be short. Accept a
            # header that is a prefix of the newest one, reject reordering.
            for name, seen, ref in (("Metrics", mh, m_header), ("Flags", fh, f_header)):
                short, long_ = (seen, ref) if len(seen) <= len(ref) else (ref, seen)
                if long_[: len(short)] != short:
                    sys.exit(f"{path.name}: {name} columns reordered or renamed vs earlier files")
                if len(seen) > len(ref):
                    if name == "Metrics":
                        m_header = seen
                    else:
                        f_header = seen
        metrics.extend(mrows)
        flags.extend(frows)
    return m_header, metrics, f_header, flags


# --------------------------------------------------------------------------
# values


def is_blank(v):
    return v in ("", BLANK, "—", "–")


def rating_columns(header):
    skip = {"date", "notes", "src"} | set(QUANTITY_COLUMNS)
    return [c for c in header if c not in skip]


def to_float(v):
    if is_blank(v):
        return None
    try:
        return float(v)
    except ValueError:
        return None


def numeric_series(rows, column, effective_zero=False):
    """{date: float} for one column, skipping blanks.

    ``effective_zero`` applies the src=chk rule: a blank flag in a row filled by
    a deliberate checklist pass was asked and answered no.
    """
    out = {}
    for row in rows:
        raw = row.get(column, BLANK)
        if is_blank(raw):
            if effective_zero and row.get("src") == "chk":
                out[row["date"]] = 0.0
            continue
        val = to_float(raw)
        if val is not None:
            out[row["date"]] = val
    return out


# --------------------------------------------------------------------------
# validation


def validate(m_header, metrics, f_header, flags):
    problems = []

    def check_dates(rows, label):
        seen = set()
        prev = None
        for row in rows:
            d = row.get("date", "")
            if not DATE_RE.match(d):
                problems.append(f"{label}: malformed date {d!r}")
                continue
            if d in seen:
                problems.append(f"{label}: duplicate row for {d}")
            seen.add(d)
            if prev and d < prev:
                problems.append(f"{label}: {d} is out of order (follows {prev})")
            prev = d
        return seen

    m_dates = check_dates(metrics, "Metrics")
    f_dates = check_dates(flags, "Flags")

    for d in sorted(m_dates - f_dates):
        problems.append(f"{d}: in Metrics but not Flags")
    for d in sorted(f_dates - m_dates):
        problems.append(f"{d}: in Flags but not Metrics")

    for row in metrics:
        for col in rating_columns(m_header):
            raw = row.get(col, BLANK)
            if is_blank(raw):
                continue
            val = to_float(raw)
            if val is None:
                problems.append(f"{row['date']} {col}: {raw!r} is not a number")
            elif not RATING_MIN <= val <= RATING_MAX:
                problems.append(f"{row['date']} {col}: {val} outside {RATING_MIN}-{RATING_MAX}")
        for col, (lo, hi) in QUANTITY_COLUMNS.items():
            raw = row.get(col, BLANK)
            if is_blank(raw):
                continue
            val = to_float(raw)
            if val is None:
                problems.append(f"{row['date']} {col}: {raw!r} is not a number")
            elif not lo <= val <= hi:
                problems.append(f"{row['date']} {col}: {val} outside {lo}-{hi}")
        note = row.get("notes", "")
        if len(note) > 200:
            problems.append(f"{row['date']} notes: {len(note)} chars, over the 200 limit")

    flag_cols = [c for c in f_header if c not in ("date", "src")]
    for row in flags:
        src = row.get("src", "")
        if src not in SRC_VALUES:
            problems.append(f"{row['date']} src: {src!r} not one of {sorted(SRC_VALUES)}")
        for col in flag_cols:
            raw = row.get(col, BLANK)
            if not is_blank(raw) and raw not in ("0", "1"):
                problems.append(f"{row['date']} {col}: {raw!r} is not 0, 1 or -")

    gaps = []
    if m_dates:
        ordered = sorted(date.fromisoformat(d) for d in m_dates)
        cur = ordered[0]
        while cur <= ordered[-1]:
            if cur.isoformat() not in m_dates:
                gaps.append(cur.isoformat())
            cur += timedelta(days=1)

    return problems, gaps


# --------------------------------------------------------------------------
# statistics


def rank(values):
    """Fractional ranks, ties averaged."""
    order = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        avg = (i + j) / 2 + 1
        for k in range(i, j + 1):
            ranks[order[k]] = avg
        i = j + 1
    return ranks


def pearson(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    dx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    dy = math.sqrt(sum((y - my) ** 2 for y in ys))
    if dx == 0 or dy == 0:
        return None
    return num / (dx * dy)


def spearman(xs, ys):
    return pearson(rank(xs), rank(ys))


def betacf(a, b, x):
    tiny, eps, itmax = 1e-30, 3e-16, 300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    if abs(d) < tiny:
        d = tiny
    d = 1.0 / d
    h = d
    for m in range(1, itmax + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < tiny:
            d = tiny
        c = 1.0 + aa / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < tiny:
            d = tiny
        c = 1.0 + aa / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < eps:
            break
    return h


def betai(a, b, x):
    """Regularized incomplete beta function."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    lbeta = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
    front = math.exp(lbeta + a * math.log(x) + b * math.log(1 - x))
    if x < (a + 1) / (a + b + 2):
        return front * betacf(a, b, x) / a
    return 1.0 - front * betacf(b, a, 1 - x) / b


def corr_pvalue(r, n):
    """Two-sided p for a correlation coefficient via the t approximation."""
    if n < 3 or r is None:
        return 1.0
    if abs(r) >= 1.0:
        return 0.0
    df = n - 2
    t = r * math.sqrt(df / (1 - r * r))
    return betai(df / 2, 0.5, df / (df + t * t))


def benjamini_hochberg(pvals, q=0.10):
    """Return the p-value threshold that controls FDR at q, or 0.0 if none pass."""
    if not pvals:
        return 0.0
    ordered = sorted(pvals)
    m = len(ordered)
    threshold = 0.0
    for i, p in enumerate(ordered, start=1):
        if p <= i / m * q:
            threshold = p
    return threshold


# --------------------------------------------------------------------------
# output


def write_csvs(m_header, metrics, f_header, flags):
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)

    def dump(path, header, rows):
        with path.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=header, extrasaction="ignore")
            writer.writeheader()
            for row in rows:
                writer.writerow({k: ("" if is_blank(row.get(k, "")) else row.get(k, "")) for k in header})

    dump(EXPORT_DIR / "metrics.csv", m_header, metrics)
    dump(EXPORT_DIR / "flags.csv", f_header, flags)

    by_date = {r["date"]: dict(r) for r in metrics}
    for row in flags:
        merged = by_date.setdefault(row["date"], {"date": row["date"]})
        for k, v in row.items():
            if k != "date":
                merged[k] = v
    joined_header = m_header + [c for c in f_header if c != "date"]
    dump(EXPORT_DIR / "daily.csv", joined_header, [by_date[d] for d in sorted(by_date)])

    return EXPORT_DIR, len(by_date)


def report(m_header, metrics, f_header, flags, min_n, top):
    print(f"Days logged: {len(metrics)}")
    if metrics:
        print(f"Range: {metrics[0]['date']} to {metrics[-1]['date']}")
    print()

    print("Coverage")
    print("-" * 52)
    total = len(metrics)
    for col in rating_columns(m_header) + [c for c in m_header if c in QUANTITY_COLUMNS]:
        filled = sum(1 for r in metrics if not is_blank(r.get(col, BLANK)))
        pct = 100 * filled / total if total else 0
        print(f"  {col:<12} {filled:>4}/{total:<4} {pct:5.0f}%")
    chk = sum(1 for r in flags if r.get("src") == "chk")
    print(f"\n  checklist rows: {chk}/{len(flags)} (blanks there count as 0)")
    for col in [c for c in f_header if c not in ("date", "src")]:
        series = numeric_series(flags, col, effective_zero=True)
        ones = sum(1 for v in series.values() if v == 1)
        n = len(series)
        rate = f"{100 * ones / n:3.0f}%" if n else "  -"
        print(f"  {col:<12} {n:>4} obs  {ones:>3} yes  {rate}")
    print()

    series = {}
    for col in rating_columns(m_header) + [c for c in m_header if c in QUANTITY_COLUMNS]:
        series[col] = numeric_series(metrics, col)
    for col in [c for c in f_header if c not in ("date", "src")]:
        series[col] = numeric_series(flags, col, effective_zero=True)

    names = [k for k, v in series.items() if len(v) >= min_n]
    results = []
    for i, a in enumerate(names):
        for b in names[i + 1 :]:
            shared = sorted(set(series[a]) & set(series[b]))
            if len(shared) < min_n:
                continue
            xs = [series[a][d] for d in shared]
            ys = [series[b][d] for d in shared]
            r = spearman(xs, ys)
            if r is None:
                continue
            results.append((abs(r), r, a, b, len(shared), corr_pvalue(r, len(shared))))

    if not results:
        print(f"No pair has {min_n}+ shared observations yet. Keep logging.")
        return

    cutoff = benjamini_hochberg([row[5] for row in results], q=0.10)
    results.sort(reverse=True)

    print(f"Correlations (Spearman, pairwise, n >= {min_n})")
    print("-" * 68)
    print(f"  {'pair':<30} {'rho':>6} {'n':>4} {'p':>8}   survives FDR 10%")
    for _, r, a, b, n, p in results[:top]:
        mark = "  *" if p <= cutoff and cutoff > 0 else ""
        print(f"  {a + ' x ' + b:<30} {r:>6.2f} {n:>4} {p:>8.4f}{mark}")
    if len(results) > top:
        print(f"  ... {len(results) - top} more pairs")
    print()
    print(f"  {len(results)} pairs tested. At p<0.05 alone, ~{len(results) * 0.05:.0f} land there by chance,")
    print("  so treat an unstarred row as a hypothesis, not a finding.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--validate", action="store_true", help="run checks only, write nothing")
    ap.add_argument("--report", action="store_true", help="print coverage and correlations")
    ap.add_argument("--min-n", type=int, default=10, help="minimum shared observations per pair (default 10)")
    ap.add_argument("--top", type=int, default=25, help="correlation rows to print (default 25)")
    args = ap.parse_args()

    m_header, metrics, f_header, flags = load()
    problems, gaps = validate(m_header, metrics, f_header, flags)

    if problems:
        print(f"{len(problems)} problem(s):", file=sys.stderr)
        for p in problems:
            print(f"  {p}", file=sys.stderr)
        print(file=sys.stderr)

    if args.validate:
        if gaps:
            shown = ", ".join(gaps[:12]) + (f" ... +{len(gaps) - 12}" if len(gaps) > 12 else "")
            print(f"{len(gaps)} unlogged day(s) in range: {shown}")
        if not problems:
            print(f"OK — {len(metrics)} days, no problems found.")
        return 1 if problems else 0

    if args.report:
        report(m_header, metrics, f_header, flags, args.min_n, args.top)
        return 0

    out, days = write_csvs(m_header, metrics, f_header, flags)
    rel = out.relative_to(REPO)
    print(f"Wrote {days} days to {rel}/ (metrics.csv, flags.csv, daily.csv)")
    if gaps:
        print(f"{len(gaps)} unlogged day(s) in range.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
