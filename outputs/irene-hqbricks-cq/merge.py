"""Join per-tool results by manifest case, preserving verdicts, statuses, and evidence."""
import argparse
import csv
from pathlib import Path

ENGINES = ("irene", "hqbricks", "autoq")
COLUMNS = ("verdict", "status", "seconds", "peak_mib", "detail")


def load(path):
    with path.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    by_id = {row["case"]: row for row in rows}
    if len(by_id) != len(rows):
        raise ValueError(f"Duplicate case ID in {path}")
    return by_id


def merge(output, inputs):
    header = ["suite", "case", "expected"] + [f"{tool}_{key}" for tool in ENGINES for key in COLUMNS]
    with output.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=header)
        writer.writeheader()
        for suite, *paths in inputs:
            records = [load(Path(path)) for path in paths]
            if any(records[0].keys() != record.keys() for record in records[1:]):
                raise ValueError(f"Incomplete tool results for {suite}")
            for case, first in records[0].items():
                assert all(record[case]["expected"] == first["expected"] for record in records)
                row = dict(suite=suite, case=case, expected=first["expected"])
                for tool, record in zip(ENGINES, records):
                    verdict = record[case]["verdict"]
                    if verdict and verdict != first["expected"]:
                        raise ValueError(f"{case}: {tool} returned {verdict}, expected {first['expected']}")
                    row.update({f"{tool}_{key}": record[case][key] for key in COLUMNS})
                writer.writerow(row)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--suite", nargs=4, action="append", required=True,
                        metavar=("NAME", "IRENE_CSV", "HQBRICKS_CSV", "AUTOQ_CSV"))
    args = parser.parse_args()
    merge(args.output, args.suite)
