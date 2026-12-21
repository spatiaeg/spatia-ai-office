#!/usr/bin/env python3
"""Coverage report for Karim's owner listings.

Reads an export of the report page's `ads` collection (one JSON object per
line, either the bare document data or {"data": {...}}) and prints:
  - listings per day, split by area (Nasr City / New Cairo) and rent / sale
  - days in the range with no listings at all (job did not run, or found nothing)
  - ad-number prefixes per source, to spot a number range that never shows up

No network access, no writes. Phone numbers and names are never printed.
"""
import argparse
import collections
import datetime as dt
import json
import re
import sys

NASR = re.compile(r"نصر|nasr", re.I)
AD_ID = re.compile(r"ID(\d{6,})")


def load(path):
    rows = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            i = line.find("{")
            if i < 0:
                continue
            try:
                obj = json.loads(line[i:])
            except ValueError:
                continue
            rows.append(obj.get("data", obj))
    return rows


def area(d):
    return "مدينة نصر" if NASR.search(str(d.get("place", ""))) else "القاهرة الجديدة"


def source(d):
    url = str(d.get("url", ""))
    if "dubizzle" in url:
        return "dubizzle"
    if "aqarmap" in url:
        return "aqarmap"
    return "other"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("export")
    ap.add_argument("--from", dest="start")
    ap.add_argument("--to", dest="end")
    a = ap.parse_args(argv)

    rows = load(a.export)
    if not rows:
        print("no listings in export", file=sys.stderr)
        return 1

    per_day = collections.Counter()
    days = set()
    prefixes = collections.Counter()
    for d in rows:
        day = str(d.get("foundAt", ""))[:10]
        days.add(day)
        per_day[(day, area(d), d.get("kind", "?"))] += 1
        m = AD_ID.search(str(d.get("url", "")))
        if m:
            prefixes[(source(d), m.group(1)[:3])] += 1

    known = sorted(x for x in days if re.match(r"\d{4}-\d{2}-\d{2}$", x))
    start = dt.date.fromisoformat(a.start or known[0])
    end = dt.date.fromisoformat(a.end or known[-1])

    print("اليوم | المنطقة | النوع | العدد")
    for key in sorted(per_day):
        print(" | ".join(map(str, key)), "|", per_day[key])

    missing = []
    cur = start
    while cur <= end:
        if cur.isoformat() not in days:
            missing.append(cur.isoformat())
        cur += dt.timedelta(days=1)
    print()
    print("أيام من غير ولا إعلان:", ", ".join(missing) if missing else "مفيش")

    print()
    print("أول 3 أرقام من رقم الإعلان (المصدر · البادئة · العدد):")
    for (src, pre), n in sorted(prefixes.items(), key=lambda kv: (-kv[1], kv[0])):
        print(f"{src} · {pre} · {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
