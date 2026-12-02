"""Prepare validated, per-summer snapshots from the DFO GS tables."""
import argparse
import csv
import hashlib
import io
import json
import math
import re
import shutil
import tempfile
from collections import defaultdict
from datetime import date
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / "config/survey.json").read_text())


def number(value):
    if value in ("NA", ""):
        return None
    result = float(value)
    if not math.isfinite(result):
        raise ValueError("Nonfinite survey value")
    return int(result) if result.is_integer() else result


def table(archive, name):
    members = [p for p in archive.namelist() if p.upper().endswith("_" + name + ".CSV")]
    if len(members) != 1:
        raise ValueError(f"Expected one {name} table")
    with archive.open(members[0]) as handle:
        yield from csv.DictReader(io.TextIOWrapper(handle, encoding="utf-8-sig"))


def write(path, data):
    path.write_text(json.dumps(data, separators=(",", ":"), ensure_ascii=False, allow_nan=False) + "\n")


def transform(raw, directory, retrieved):
    date.fromisoformat(retrieved)
    with ZipFile(io.BytesIO(raw)) as archive:
        taxa = {}
        for row in table(archive, "GSSPECIES"):
            code = str(int(row["CODE"]))
            if code in taxa:
                raise ValueError(f"Duplicate taxon {code}")
            taxa[code] = [value.capitalize() if value not in ("NA", "") else None
                          for value in (row["COMM"], row["SCI_NAME"])]
        tows = {}
        years = defaultdict(list)
        dates = []
        for row in table(archive, "GSINF"):
            day = date.fromisoformat(row["SDATE"])
            key = (row["MISSION"], int(row["SETNO"]))
            if key in tows:
                raise ValueError(f"Duplicate tow {key}")
            lon, lat = number(row["SLONG"]), number(row["SLAT"])
            if lon is None or lat is None or not (-180 <= lon <= 180 and -90 <= lat <= 90):
                raise ValueError(f"Invalid tow start {key}")
            tow = dict(id=f"{key[0]}-{key[1]}", day=day.isoformat(), lon=lon, lat=lat,
                       stratum=row["STRAT"], gear=row["GEARDESC"], depth=number(row["DEPTH"]),
                       duration=number(row["DUR"]), distance=number(row["DIST"]),
                       surface=number(row["SURF_TEMP"]), bottom=number(row["BOTT_TEMP"]), catch=[])
            tows[key] = tow
            years[day.year].append(tow)
            dates.append(day.isoformat())
        unidentified = 0
        seen = set()
        for row in table(archive, "GSCAT"):
            key = (row["MISSION"], int(row["SETNO"]))
            tow = tows[key]
            mass, pieces = number(row["TOTWGT"]), number(row["TOTNO"])
            code = row["SPEC"]
            if code == "NA" and mass is None and pieces is None:
                unidentified += 1
                continue
            if code not in taxa or (key, code) in seen:
                raise ValueError(f"Unmatched or duplicate catch {key} {code}")
            if any(v is not None and v < 0 for v in (mass, pieces)):
                raise ValueError(f"Negative catch {key}")
            seen.add((key, code))
            tow["catch"].append([int(code), mass, pieces])
        if not years or not seen:
            raise ValueError("Empty survey")
        for year, rows in sorted(years.items()):
            for tow in rows:
                tow["catch"].sort(key=lambda r: r[0])
            rows.sort(key=lambda tow: (tow["day"], tow["id"].split("-")[0], int(tow["id"].split("-")[1])))
            write(directory / f"{year}.json", rows)
        if not {CONFIG["default"], *(item["id"] for item in CONFIG["logs"])} <= {r["id"] for r in tows.values()}:
            raise ValueError("Review the featured tow IDs against this release")
        write(directory / "index.json", dict(years=sorted(years), taxa=taxa, default=CONFIG["default"]))
        write(directory / "status.json", dict(retrieved=retrieved, through=max(dates), start=min(dates),
              records=len(tows), catches=len(seen), empty_catch_rows=unidentified,
              observed_taxa=len({code for _, code in seen}), years=len(years),
              sha256=hashlib.sha256(raw).hexdigest(), archive=CONFIG["archive"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zip", type=Path, help="Read a previously downloaded SUMMER archive")
    parser.add_argument("--retrieved", default=date.today().isoformat(), help="Actual archive retrieval date")
    args = parser.parse_args()
    if args.zip:
        raw = args.zip.read_bytes()
    else:
        with urlopen(CONFIG["archive"], timeout=90) as response:
            raw = response.read()
    with tempfile.TemporaryDirectory() as temporary:
        stage = Path(temporary)
        transform(raw, stage, args.retrieved)
        target = ROOT / "web/data"
        target.mkdir(exist_ok=True)
        for path in stage.iterdir():
            shutil.copyfile(path, target / path.name)
        for path in target.glob("[0-9][0-9][0-9][0-9].json"):
            if not (stage / path.name).exists():
                path.unlink()
        print((target / "status.json").read_text().strip())


if __name__ == "__main__":
    main()
