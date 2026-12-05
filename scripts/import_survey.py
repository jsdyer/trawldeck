"""Prepare validated, per-summer snapshots from the DFO GS tables."""
import argparse
import csv
import hashlib
import io
import json
import math
import tempfile
from collections import defaultdict
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / "config/survey.json").read_text())
MAX_ARCHIVE_BYTES = 16_000_000
MAX_TABLE_BYTES = 80_000_000
REQUIRED_FIELDS = {
    "GSINF": "MISSION SETNO SDATE STRAT SLAT SLONG DUR DIST DEPTH SURF_TEMP BOTT_TEMP GEARDESC",
    "GSCAT": "MISSION SETNO SPEC TOTWGT TOTNO",
    "GSSPECIES": "SCI_NAME COMM CODE",
}


def number(value):
    if value in ("NA", ""):
        return None
    result = float(value)
    if not math.isfinite(result):
        raise ValueError("Nonfinite survey value")
    return int(result) if result.is_integer() else result


def table(archive, name):
    members = [member for member in archive.infolist() if member.filename.upper().endswith("_" + name + ".CSV")]
    if len(members) != 1:
        raise ValueError(f"Expected one {name} table")
    if members[0].file_size > MAX_TABLE_BYTES:
        raise ValueError(f"The {name} table exceeds the size limit")
    with archive.open(members[0]) as handle:
        records = csv.DictReader(io.TextIOWrapper(handle, encoding="utf-8-sig", newline=""))
        fields = records.fieldnames or []
        if len(set(fields)) != len(fields) or not set(REQUIRED_FIELDS[name].split()).issubset(fields):
            raise ValueError(f"DFO changed the {name} columns")
        yield from records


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


def publish(raw, target, retrieved, online):
    previous_path = target / "status.json"
    before = json.loads(previous_path.read_text()) if previous_path.exists() else {}
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as temporary:
        stage = Path(temporary) / "data"
        stage.mkdir()
        transform(raw, stage, retrieved)
        receipt_path = stage / "status.json"
        receipt = json.loads(receipt_path.read_text())
        if before:
            old_years = json.loads((target / "index.json").read_text())["years"]
            new_years = json.loads((stage / "index.json").read_text())["years"]
            if (not set(old_years).issubset(new_years) or receipt["through"] < before["through"] or receipt["start"] > before["start"]
                    or receipt["records"] < before["records"] * 0.9 or receipt["catches"] < before["catches"] * 0.9):
                raise ValueError("The archive lost previously published coverage. Review the source before replacing it.")
        if receipt["sha256"] == before.get("sha256") and receipt["archive"] == before.get("archive"):
            receipt["retrieved"] = before["retrieved"]
            if before.get("checked_at"):
                receipt["checked_at"] = before["checked_at"]
        if online:
            receipt["checked_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        write(receipt_path, receipt)
        backup = stage.with_name("previous")
        if target.exists():
            target.replace(backup)
        try:
            stage.replace(target)
        except OSError:
            if backup.exists():
                backup.replace(target)
            raise
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zip", type=Path, help="Read a previously downloaded SUMMER archive")
    parser.add_argument("--retrieved", default=datetime.now(timezone.utc).date().isoformat(), help="Actual archive retrieval date")
    args = parser.parse_args()
    if args.zip:
        with args.zip.open("rb") as response:
            raw = response.read(MAX_ARCHIVE_BYTES + 1)
    else:
        request = Request(CONFIG["archive"], headers={"User-Agent": "CoolCode Trawl Deck archive importer"})
        with urlopen(request, timeout=90) as response:
            raw = response.read(MAX_ARCHIVE_BYTES + 1)
    if len(raw) > MAX_ARCHIVE_BYTES:
        raise ValueError("DFO ZIP exceeds the 16 MB download limit")
    print(json.dumps(publish(raw, ROOT / "web/data", args.retrieved, online=args.zip is None)))


if __name__ == "__main__":
    main()
