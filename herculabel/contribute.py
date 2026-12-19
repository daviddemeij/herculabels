"""Prepare a contribution: rows of a new annotation (ink or no ink), checked by the same rules as the library and
flagged for the 3D prize. A new zone is proposed by adding its entry to catalogue.json in the same pull request.

Usage: python -m herculabel.contribute rows.parquet --catalogue catalogue.json --out contributed.parquet
       python -m herculabel.contribute --check-catalogue [--catalogue catalogue.json]"""
from __future__ import annotations

import argparse
import sys

import pyarrow.parquet as pq

from . import catalogue as C
from . import records as R


def prepare(cat: dict, rows: list):
    """(table in SCHEMA with prize flags, problems); problems empty: ready for a pull request."""
    zones = {z["id"] for z in cat["zones"]}
    unknown = sorted({r.get("zone") for r in rows} - zones)
    if unknown:
        return None, [f"unknown zone(s) {unknown}: add the zone to catalogue.json first"]
    t = R.from_rows(cat, rows)
    return t, R.check(cat, t)


def main(argv=None) -> int:
    a = argparse.ArgumentParser()
    a.add_argument("rows", nargs="?")
    a.add_argument("--catalogue")
    a.add_argument("--out")
    a.add_argument("--check-catalogue", action="store_true", help="check every zone of the catalogue and stop")
    o = a.parse_args(argv)
    cat = C.load(o.catalogue)
    if o.check_catalogue:
        problems = C.catalogue_problems(cat)
        print("\n".join(problems) or f"catalogue complete: {len(cat['zones'])} zones")
        return 1 if problems else 0
    if not (o.rows and o.out):
        a.error("rows and --out are needed to prepare a contribution")
    t, problems = prepare(cat, pq.read_table(o.rows).to_pylist())
    if problems:
        print("\n".join(problems[:50]))
        return 1
    pq.write_table(t, o.out)
    print(f"{t.num_rows} rows ready, {sum(t.column('prize_3d').to_pylist())} allowed for the 3D prize: {o.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
