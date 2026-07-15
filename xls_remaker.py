#!/usr/bin/env python3
"""
xls-remaker — Rigaku QuantEZ spreadsheet cleaner (stdlib only).

Reads .xlsx files from data-to-process/, extracts Component / Analyzed value
rows from the Analysis Results section, and writes a pivoted output.csv.

Requires: Python 3. No pip packages. No PHP. No xlsx2csv.
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
import zipfile
from collections import OrderedDict
from pathlib import Path
from xml.etree import ElementTree as ET

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
STOP_MARKERS = (
    "<<notes>>",
    "3. sample spectrum",
    "sample spectrum",
)
BANNER = r"""
▒██   ██▒ ██▓      ██████  ██▀███  ▓█████  ███▄ ▄███▓ ▄▄▄       ██ ▄█▀▓█████  ██▀███  
▒▒ █ █ ▒░▓██▒    ▒██    ▒ ▓██ ▒ ██▒▓█   ▀ ▓██▒▀█▀ ██▒▒████▄     ██▄█▒ ▓█   ▀ ▓██ ▒ ██▒
░░  █   ░▒██░    ░ ▓██▄   ▓██ ░▄█ ▒▒███   ▓██    ▓██░▒██  ▀█▄  ▓███▄░ ▒███   ▓██ ░▄█ ▒
 ░ █ █ ▒ ▒██░      ▒   ██▒▒██▀▀█▄  ▒▓█  ▄ ▒██    ▒██ ░██▄▄▄▄██ ▓██ █▄ ▒▓█  ▄ ▒██▀▀█▄  
▒██▒ ▒██▒░██████▒▒██████▒▒░██▓ ▒██▒░▒████▒▒██▒   ░██▒ ▓█   ▓██▒▒██▒ █▄░▒████▒░██▓ ▒██▒
▒▒ ░ ░▓ ░░ ▒░▓  ░▒ ▒▓▒ ▒ ░░ ▒▓ ░▒▓░░░ ▒░ ░░ ▒░   ░  ░ ▒▒   ▓▒█░▒ ▒▒ ▓▒░░ ▒░ ░░ ▒▓ ░▒▓░
░░   ░▒ ░░ ░ ▒  ░░ ░▒  ░ ░  ░▒ ░ ▒░ ░ ░  ░░  ░      ░  ▒   ▒▒ ░░ ░▒ ▒░ ░ ░  ░  ░▒ ░ ▒░
 ░    ░    ░ ░   ░  ░  ░    ░░   ░    ░   ░      ░     ░   ▒   ░ ░░ ░    ░     ░░   ░ 
 ░    ░      ░  ░      ░     ░        ░  ░       ░         ░  ░░  ░      ░  ░   ░     
                                                                                      """

OUTRO = r"""⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⣀⣀⣀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⣀⠤⠄⠒⠋⠉⠉⠉⠉⠉⠉⠉⠑⠒⠢⢄⣀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⢀⡠⠖⠉⠀⠀⠀⠀⠀⠀⠀⠀⢸⠋⣑⡦⣄⠀⠀⠀⠈⠙⠢⣄⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠴⠿⠷⠶⣶⣦⣤⣤⣀⡀⠀⠀⠀⢸⣿⡀⠉⠛⢽⢦⣀⠀⠀⠀⠀⠑⢄⣀⣀⣠⡤⢴⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠈⠙⣻⡿⠟⠒⠀⠀⢾⣙⣇⡠⠖⠋⠉⡉⠀⠀⠀⠀⠀⠈⠻⡏⠀⠀⡸⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⢀⡤⠊⠁⠀⠀⠀⠀⠀⠈⠿⠏⠀⡠⠊⢉⣉⡉⠲⢄⠀⠀⠀⠀⢹⣄⣰⠃⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⡰⠋⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⣰⠁⡼⠋⠉⠙⢷⣌⣣⡀⠀⠀⠚⣡⡯⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⢀⡞⠁⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠇⣸⠀⠀⣠⡀⠀⢻⣟⠓⠀⠀⢸⢿⠷⡞⠉⠒⢄⠀⠀⣀⡀⠀⠀⠀⠀
⠀⢀⡞⠀⠀⠀⠀⠀⠀⠀⣀⣤⠀⠀⠀⠀⠀⠀⢿⠀⢀⣯⡽⠀⠀⢿⡄⠀⢸⣿⣸⠀⠈⢆⠀⠈⡷⠉⢁⣈⣑⣄⠀⠀
⠀⡸⠀⠀⠀⠀⣀⣤⣶⣿⡿⠋⠀⠀⠀⠀⢀⣠⡬⢧⣸⣿⠃⠀⠀⠀⢣⣀⣾⣿⣏⡀⠀⢀⡇⠀⡇⡴⢉⣀⠤⠼⣧⠀
⢀⠇⠀⠀⣠⣾⠿⠛⠉⡟⠀⠀⠀⠀⠀⢳⣼⡋⢶⢾⡉⠓⠤⡠⠤⠒⠊⠙⣿⣿⠿⠃⠀⣸⡇⠀⢉⣇⡼⢀⡠⠤⣼⡇
⠘⠀⣠⡾⠋⠁⠀⠀⡼⠀⠀⠀⠀⠀⣴⣾⣿⣷⣌⡑⠛⠢⠄⠀⠀⢀⣀⡤⠚⠁⠀⠀⣰⡇⠹⣶⡏⠀⢹⡏⢀⣠⣼⠀
⢸⡾⠋⠀⠀⠀⠀⠀⡇⠀⠀⠀⣠⣾⡿⠟⢛⣻⠿⠛⠋⡿⠓⢛⡽⠟⠣⣄⠀⠀⠀⠀⢿⠾⡄⠙⠳⠤⣤⡭⠿⠛⠁⠀
⠀⠁⠀⠀⠀⠀⠀⢰⡇⠀⠀⣴⡿⠋⡴⠊⢁⡠⠴⠚⡏⠀⢀⡏⠀⠀⠀⠈⢏⠒⠢⠒⠉⢦⡀⠀⣰⡾⠋⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⢠⡇⠀⣼⠋⠀⠀⢧⠀⠘⣿⢳⢤⣸⣦⡀⡇⠀⠀⠀⠀⢸⠓⠦⠤⠔⠊⠉⠉⠁⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⢇⣸⠁⠀⠀⠀⣼⣷⣤⠎⠘⢒⡇⠈⠉⢻⡄⠀⠀⢀⡞⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠘⡇⠀⠀⠀⠀⠘⢺⣶⠆⣠⠞⠁⠀⠀⢸⠱⣤⣴⠋⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢻⣿⣄⣀⠀⢀⢠⣿⡾⢿⠃⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢘⣷⡿⠿⡿⠛⡿⣹⠁⡏⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⡰⠁⣰⢁⠇⢰⠃⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢀⣠⠤⢴⠁⢠⣿⣞⣀⣼⠷⠦⡀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢰⠁⠸⣤⡯⠤⠟⠛⡦⠀⣀⠤⢶⡃⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢠⠞⢷⡦⠀⠀⢠⡔⢯⠁⣀⣉⣉⡠⢿⣀⡀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⣀⡤⠜⠓⠶⣤⣄⣀⣀⣼⡞⠛⡟⠉⠀⠀⢀⠔⠛⠓⠢⢄⡀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⣠⣾⣁⣀⡀⠀⠀⠀⠑⢄⠀⠀⢧⣼⠀⠀⠀⡴⠁⠀⠀⠀⠀⠀⠈⠳⡀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⣠⠞⠁⠀⠀⠀⠉⠢⡀⠀⠀⠈⡆⢀⣾⣿⣀⣀⢸⡁⠀⠀⠀⠀⠀⠀⠀⢀⣹⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⡴⠁⠀⠀⠀⠀⠀⠀⠀⠘⡀⠀⣠⡿⠟⠁⠉⠉⠛⠛⠛⠿⠶⠶⠶⠶⠿⠛⠛⠋⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⣥⡀⠀⠀⠀⠀⠀⢀⣀⣤⡷⠟⠉⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠉⠛⠻⠶⠶⠾⠛⠛⠉⠁⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀

|== Hey kids, it's me Sonic ===|
|==============================|
| I processed your excel       |
| spreadsheet whatchamacallits |
| to the file 'output.csv'.    |
|                              |
| Gotta go fight Dr. Robotnik  |
| now, see ya later!           |
|______________________________|
|DONT DO THE DRUGS!            |
"""


def col_row(ref: str) -> tuple[int, int]:
    match = re.fullmatch(r"([A-Z]+)(\d+)", ref)
    if not match:
        raise ValueError(f"bad cell ref: {ref}")
    col = 0
    for ch in match.group(1):
        col = col * 26 + (ord(ch) - 64)
    return col - 1, int(match.group(2)) - 1


def cell_text(node: ET.Element, shared: list[str]) -> str | None:
    cell_type = node.get("t")
    if cell_type == "inlineStr":
        texts = [
            t.text or ""
            for t in node.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t")
        ]
        return "".join(texts)
    value = node.find("m:v", NS)
    if value is None or value.text is None:
        return None
    if cell_type == "s":
        return shared[int(value.text)]
    return value.text


def read_shared_strings(zf: zipfile.ZipFile) -> list[str]:
    path = "xl/sharedStrings.xml"
    if path not in zf.namelist():
        return []
    root = ET.fromstring(zf.read(path))
    strings: list[str] = []
    for si in root.findall("m:si", NS):
        texts = [
            t.text or ""
            for t in si.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t")
        ]
        strings.append("".join(texts))
    return strings


def first_sheet_path(zf: zipfile.ZipFile) -> str:
    # Prefer the first worksheet relationship; fall back to sheet1.xml.
    rels = "xl/_rels/workbook.xml.rels"
    if rels in zf.namelist():
        root = ET.fromstring(zf.read(rels))
        for rel in root:
            target = rel.get("Target", "")
            if "worksheet" in target or target.startswith("worksheets/"):
                return "xl/" + target.lstrip("/")
    return "xl/worksheets/sheet1.xml"


def load_sheet_rows(xlsx_path: Path) -> dict[int, dict[int, str]]:
    with zipfile.ZipFile(xlsx_path) as zf:
        shared = read_shared_strings(zf)
        sheet = ET.fromstring(zf.read(first_sheet_path(zf)))
        rows: dict[int, dict[int, str]] = {}
        for cell in sheet.findall(".//m:c", NS):
            ref = cell.get("r")
            if not ref:
                continue
            col, row = col_row(ref)
            text = cell_text(cell, shared)
            if text is None:
                continue
            cleaned = text.replace("\t", "").strip()
            if cleaned == "":
                continue
            rows.setdefault(row, {})[col] = cleaned
        return rows


def row_values(row: dict[int, str]) -> list[str]:
    return list(row.values())


def find_sample_name(rows: dict[int, dict[int, str]], fallback: str) -> str:
    for row_idx in sorted(rows):
        cells = rows[row_idx]
        for col, value in cells.items():
            if value.lower().rstrip(":") == "sample name":
                # QuantEZ stores the name in a later (often merged) cell on the same row.
                later = [cells[c] for c in sorted(cells) if c > col]
                if later:
                    return later[0]
    return fallback


def find_header(rows: dict[int, dict[int, str]]) -> tuple[int, int, int]:
    """Return (header_row, component_col, value_col)."""
    for row_idx in sorted(rows):
        cells = rows[row_idx]
        comp_col = value_col = None
        for col, value in cells.items():
            low = value.lower()
            if low == "component":
                comp_col = col
            elif low == "analyzed value":
                value_col = col
        if comp_col is not None and value_col is not None:
            return row_idx, comp_col, value_col
    raise ValueError("could not find Component / Analyzed value header row")


def is_stop_row(cells: dict[int, str]) -> bool:
    joined = " ".join(v.lower() for v in cells.values())
    return any(marker in joined for marker in STOP_MARKERS)


def extract_results(rows: dict[int, dict[int, str]]) -> OrderedDict[str, str]:
    header_row, comp_col, value_col = find_header(rows)
    results: OrderedDict[str, str] = OrderedDict()
    empty_streak = 0

    for row_idx in range(header_row + 1, max(rows) + 1):
        cells = rows.get(row_idx, {})
        if not cells:
            empty_streak += 1
            if empty_streak >= 3 and results:
                break
            continue
        empty_streak = 0
        if is_stop_row(cells):
            break

        component = cells.get(comp_col)
        value = cells.get(value_col)
        if not component:
            continue
        if component.lower() in {"component", "no.", "no"}:
            continue
        if value is None:
            continue
        results[component] = value

    if not results:
        raise ValueError("no analysis result rows found")
    return results


def process_file(path: Path) -> tuple[str, OrderedDict[str, str]]:
    rows = load_sheet_rows(path)
    sample = find_sample_name(rows, fallback=path.stem)
    values = extract_results(rows)
    return sample, values


def write_output(
    samples: list[tuple[str, OrderedDict[str, str]]],
    out_path: Path,
    sort_components: bool,
) -> None:
    # Preserve first-file order; later files may introduce extra components.
    components: OrderedDict[str, None] = OrderedDict()
    for _, values in samples:
        for component in values:
            components.setdefault(component, None)

    ordered = list(components)
    if sort_components:
        priority = {"Total": 0, "H2O": 1}

        def sort_key(name: str) -> tuple[int, str]:
            return (priority.get(name, 100), name.lower())

        ordered = sorted(ordered, key=sort_key)

    with out_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["Component", *[name for name, _ in samples]])
        for component in ordered:
            writer.writerow(
                [component, *[values.get(component, "") for _, values in samples]]
            )


def discover_xlsx(folder: Path) -> list[Path]:
    files = sorted(
        p for p in folder.iterdir() if p.suffix.lower() == ".xlsx" and not p.name.startswith("~$")
    )
    return files


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Clean Rigaku QuantEZ .xlsx exports into one pivoted CSV."
    )
    parser.add_argument(
        "-i",
        "--input-dir",
        type=Path,
        default=Path(__file__).resolve().parent / "data-to-process",
        help="Folder of .xlsx files (default: ./data-to-process)",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path(__file__).resolve().parent / "output.csv",
        help="Output CSV path (default: ./output.csv)",
    )
    parser.add_argument(
        "--sort",
        action="store_true",
        help="Sort components (Total/H2O first, then A–Z). Default keeps first-file order.",
    )
    parser.add_argument(
        "--use-filename",
        action="store_true",
        help="Use each .xlsx filename (minus extension) as the column header instead of Sample name.",
    )
    parser.add_argument("--quiet", action="store_true", help="Skip the glorious ASCII art.")
    args = parser.parse_args(argv)

    if not args.quiet:
        print(BANNER)

    if not args.input_dir.is_dir():
        print(f"Input folder not found: {args.input_dir}", file=sys.stderr)
        return 1

    files = discover_xlsx(args.input_dir)
    if not files:
        print(f"No .xlsx files in {args.input_dir}", file=sys.stderr)
        return 1

    samples: list[tuple[str, OrderedDict[str, str]]] = []
    used_names: dict[str, int] = {}

    for path in files:
        try:
            sample_name, values = process_file(path)
        except Exception as exc:  # noqa: BLE001 - fail loud with a useful path
            print(f"Failed on {path.name}: {exc}", file=sys.stderr)
            return 1

        name = path.stem if args.use_filename else sample_name

        # Deduplicate column names if the same label appears more than once.
        count = used_names.get(name, 0) + 1
        used_names[name] = count
        if count > 1:
            name = f"{name} ({count})"

        samples.append((name, values))
        print(f"  ✓ {path.name} → {name} ({len(values)} components)")

    write_output(samples, args.output, sort_components=args.sort)
    if not args.quiet:
        print(OUTRO.replace("output.csv", args.output.name))
    else:
        print(f"Wrote {args.output} ({len(samples)} samples).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
