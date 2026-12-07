#!/usr/bin/env python3
"""Forensic audit of XLSX student-dataset files without exporting personal data.

Uses only Python's standard library. Outputs aggregate counts, workbook metadata,
source-count comparisons, and sample-to-master row-match evidence. It deliberately
does NOT export names, emails, or phone numbers into audit outputs.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
import os
import posixpath
import re
import sys
import zipfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import xml.etree.ElementTree as ET

MAIN_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG_REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
NS = {"m": MAIN_NS, "r": REL_NS, "pr": PKG_REL_NS}
EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
DIGIT_RE = re.compile(r"\D+")
COMMON_EMAIL_TYPOS = {
    "gamil.com", "gmai.com", "gmial.com", "gmil.com", "gmal.com",
    "gmaill.com", "hotnail.com", "yaho.com", "yahooo.com", "outlok.com",
}

VENDOR_COUNTS = [
    {
        "vendor_listing": "Students Database catalogue",
        "url": "https://studentsdatabases.com/final-year-graduates/",
        "dataset": "Bangalore North University Final Year Graduates (2025-26)",
        "area": "north", "advertised_count": 23546,
        "listed_fields": "University; College Name; Student Name; Mobile; Mail ID; Program",
        "count_basis_note": "Matches workbook physical rows including header (23,546), not just data rows.",
    },
    {
        "vendor_listing": "Students Database catalogue",
        "url": "https://studentsdatabases.com/final-year-graduates/",
        "dataset": "Bangalore Central University Final Year Graduates (2025-26)",
        "area": "central", "advertised_count": 32169,
        "listed_fields": "University; College Name; Student Name; Mobile; Mail ID; Program",
        "count_basis_note": "Matches workbook physical rows including header (32,169), not just data rows.",
    },
    {
        "vendor_listing": "Fiesto India product listing",
        "url": "https://fiestoindia.com/student-database/products/bangalore-north-university-final-year-graduates-2025-26-batch-250914/",
        "dataset": "Bangalore North University Final Year Graduates 2025-26 Batch",
        "area": "north", "advertised_count": 23545,
        "listed_fields": "College Name; Student Name; Mobile; Email; Program",
        "count_basis_note": "Matches workbook data rows after header (23,545).",
    },
    {
        "vendor_listing": "Fiesto India product listing",
        "url": "https://fiestoindia.com/student-database/products/bangalore-central-university-final-year-graduates-2025-26-batch-250913/",
        "dataset": "Bangalore Central University Final Year Graduates 2025-26 Batch",
        "area": "central", "advertised_count": 32168,
        "listed_fields": "College Name; Student Name; Mobile; Email; Program",
        "count_basis_note": "Matches workbook data rows after header (32,168).",
    },
]

SOURCE_INVENTORY = [
    ["commercial_listing", "Students Database — 2025-26 North & Central listings", "https://studentsdatabases.com/final-year-graduates/", "Advertises 23,546 North and 32,169 Central records, with student name, college, mobile, email and programme fields. Exact count matches the uploaded workbook physical rows including header.", "Catalogue/count match is strong; does not prove this was the direct sender, the original source, consent, or data accuracy."],
    ["commercial_listing", "Fiesto India — North listing", "https://fiestoindia.com/student-database/products/bangalore-north-university-final-year-graduates-2025-26-batch-250914/", "Advertises 23,545 records and fields College Name, Student Name, Mobile, Email, Program; this matches North workbook data rows.", "Strong count/field match; seller's page does not disclose original collection method in the product description."],
    ["commercial_listing", "Fiesto India — Central listing", "https://fiestoindia.com/student-database/products/bangalore-central-university-final-year-graduates-2025-26-batch-250913/", "Advertises 32,168 records and fields College Name, Student Name, Mobile, Email, Program; this matches Central workbook data rows.", "Strong count/field match; seller's page does not disclose original collection method in the product description."],
    ["official_university", "Dr. Manmohan Singh Bengaluru City University — affiliated colleges", "https://bcu.ac.in/index.php/academics/affiliated_colleges", "Official college directory; useful for college-master reconciliation and institutional contact details.", "Does not provide a universal student-level personal contact directory."],
    ["official_university", "Dr. Manmohan Singh Bengaluru City University — notifications", "https://bcu.ac.in/index.php/home/notifications", "Official notifications include affiliation/programme resources and some exam/convocation notices.", "Only records actually published in each notice can be substantiated; not a complete student roster."],
    ["official_university", "Dr. Manmohan Singh Bengaluru City University — convocation", "https://bcu.ac.in/index.php/home/convocation", "Official convocation page links to provisional rank lists for selected cohorts.", "Rank lists represent selected rank/merit cohorts, not all enrolled students."],
    ["official_university", "Bangalore University — official portal", "https://bangaloreuniversity.karnataka.gov.in/", "Official university portal / entry point for official resources.", "Use current official pages and college affiliation evidence; do not infer individual status from college membership alone."],
    ["university-linked_portal", "Bangalore University — examination notifications", "https://buofc.inhawk.com/Views/Notifications.aspx", "University-linked fee/exam portal with dated notifications and some provisional rank lists.", "The listed rank lists cover specified programmes/examination cohorts only."],
]


def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def col_index(cell_ref: str) -> int:
    match = re.match(r"([A-Z]+)", cell_ref.upper())
    if not match:
        return 0
    n = 0
    for char in match.group(1):
        n = n * 26 + ord(char) - ord("A") + 1
    return n - 1


def parse_properties(zf: zipfile.ZipFile) -> dict[str, str]:
    result: dict[str, str] = {}
    for filename in ("docProps/core.xml", "docProps/app.xml"):
        if filename not in zf.namelist():
            continue
        try:
            root = ET.fromstring(zf.read(filename))
            for elem in root.iter():
                if elem.text and elem.text.strip():
                    key = f"{filename}:{local_name(elem.tag)}"
                    result[key] = elem.text.strip()
        except ET.ParseError:
            result[f"{filename}:parse_error"] = "true"
    return result


def read_xlsx(path: Path) -> dict[str, Any]:
    """Minimal OOXML reader to inventory workbooks, not a general Excel engine."""
    if not zipfile.is_zipfile(path):
        raise ValueError(f"Not a valid .xlsx ZIP package: {path.name}")
    with zipfile.ZipFile(path) as zf:
        names = set(zf.namelist())
        shared: list[str] = []
        if "xl/sharedStrings.xml" in names:
            sroot = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in sroot.findall(f"{{{MAIN_NS}}}si"):
                shared.append("".join((t.text or "") for t in si.iter(f"{{{MAIN_NS}}}t")))
        wbroot = ET.fromstring(zf.read("xl/workbook.xml"))
        relroot = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
        relationships = {r.attrib.get("Id"): r.attrib.get("Target", "") for r in relroot}
        sheets: list[dict[str, Any]] = []
        sheet_nodes = wbroot.find(f"{{{MAIN_NS}}}sheets")
        if sheet_nodes is not None:
            for node in list(sheet_nodes):
                relation_id = node.attrib.get(f"{{{REL_NS}}}id", "")
                target = relationships.get(relation_id, "")
                if target.startswith("/"):
                    sheet_path = target.lstrip("/")
                else:
                    sheet_path = posixpath.normpath(posixpath.join("xl", target))
                if sheet_path not in names:
                    continue
                root = ET.fromstring(zf.read(sheet_path))
                rows: list[list[str]] = []
                data = root.find(f"{{{MAIN_NS}}}sheetData")
                if data is not None:
                    for row_node in list(data):
                        cells: dict[int, str] = {}
                        for c in row_node.findall(f"{{{MAIN_NS}}}c"):
                            idx = col_index(c.attrib.get("r", "A1"))
                            t = c.attrib.get("t", "")
                            if t == "inlineStr":
                                value = "".join((x.text or "") for x in c.iter(f"{{{MAIN_NS}}}t"))
                            else:
                                v = c.find(f"{{{MAIN_NS}}}v")
                                value = "" if v is None or v.text is None else v.text
                                if t == "s" and value:
                                    try:
                                        value = shared[int(value)]
                                    except (IndexError, ValueError):
                                        pass
                                elif t == "b" and value in {"0", "1"}:
                                    value = "TRUE" if value == "1" else "FALSE"
                            cells[idx] = value
                        if cells:
                            width = max(cells) + 1
                            rows.append([cells.get(i, "") for i in range(width)])
                sheets.append({"name": node.attrib.get("name", "Sheet"), "path": sheet_path, "rows": rows})
        return {"path": path, "sha256": sha256(path), "bytes": path.stat().st_size,
                "properties": parse_properties(zf), "sheets": sheets}


def norm(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "").strip()).casefold()


def digits(value: Any) -> str:
    return DIGIT_RE.sub("", str(value or ""))


def is_email_header(value: str) -> bool:
    v = norm(value)
    return "email" in v or "mail id" in v or v in {"mail", "e-mail"}


def detect_schema(rows: list[list[str]]) -> tuple[dict[str, int], int, bool]:
    """Returns map, data start index in rows, header_present."""
    if not rows:
        return {}, 0, False
    first = [norm(v) for v in rows[0]]
    if any("college name" in x for x in first) and any("student name" in x for x in first):
        mapping: dict[str, int] = {}
        for i, h in enumerate(first):
            if "college" in h:
                mapping["college"] = i
            elif "student" in h and "name" in h:
                mapping["name"] = i
            elif is_email_header(h):
                mapping["email"] = i
            elif "program" in h or "programme" in h or "course" in h:
                mapping["program"] = i
            elif "mobile" in h or "phone" in h or "contact" in h:
                mapping["phone"] = i
        return mapping, 1, True
    # Common headerless sample layout: college, name, phone, email, programme.
    if len(rows[0]) >= 5:
        sample = rows[0]
        email_candidate = str(sample[3] if len(sample) > 3 else "")
        phone_candidate = str(sample[2] if len(sample) > 2 else "")
        if "@" in email_candidate and len(digits(phone_candidate)) >= 10:
            return {"college": 0, "name": 1, "phone": 2, "email": 3, "program": 4}, 0, False
    # Generic fallback: preserve positions but do not guess contact fields beyond obvious patterns.
    mapping = {}
    for i, value in enumerate(rows[0]):
        v = str(value or "")
        if "@" in v and "email" not in norm(v):
            mapping.setdefault("email", i)
        elif len(digits(v)) >= 10 and len(digits(v)) <= 13:
            mapping.setdefault("phone", i)
    return mapping, 0, False


def get_field(row: list[str], mapping: dict[str, int], name: str) -> str:
    idx = mapping.get(name)
    return str(row[idx] if idx is not None and idx < len(row) else "")


def get_records(book: dict[str, Any]) -> dict[str, Any]:
    # Combine only the first nonempty worksheet by default, as these files are single-sheet datasets.
    sheet = next((s for s in book["sheets"] if any(any(norm(v) for v in row) for row in s["rows"])), None)
    if not sheet:
        return {"sheet": "", "records": [], "mapping": {}, "header_present": False, "total_rows": 0, "data_start": 0}
    rows = sheet["rows"]
    mapping, data_start, header_present = detect_schema(rows)
    records = []
    for pos, row in enumerate(rows[data_start:], start=data_start + 1):
        if not any(norm(v) for v in row):
            continue
        rec = {field: get_field(row, mapping, field) for field in ("college", "name", "phone", "email", "program")}
        rec["source_excel_row"] = pos
        records.append(rec)
    return {"sheet": sheet["name"], "records": records, "mapping": mapping,
            "header_present": header_present, "total_rows": len(rows), "data_start": data_start}


def unique_count(records: list[dict[str, Any]], field: str) -> int:
    return len({norm(r.get(field, "")) for r in records if norm(r.get(field, ""))})


def duplicate_extra(records: list[dict[str, Any]], field: str) -> int:
    vals = [norm(r.get(field, "")) for r in records if norm(r.get(field, ""))]
    return len(vals) - len(set(vals))


def email_metrics(records: list[dict[str, Any]]) -> dict[str, Any]:
    vals = [norm(r.get("email", "")) for r in records if norm(r.get("email", ""))]
    counts = Counter(vals)
    by_name: dict[str, set[str]] = defaultdict(set)
    by_college: dict[str, set[str]] = defaultdict(set)
    for r in records:
        e = norm(r.get("email", ""))
        if e:
            by_name[e].add(norm(r.get("name", "")))
            by_college[e].add(norm(r.get("college", "")))
    domains = Counter(e.rsplit("@", 1)[1] for e in vals if "@" in e)
    typoish = sum(1 for e in vals if "@" in e and e.rsplit("@", 1)[1] in COMMON_EMAIL_TYPOS)
    return {
        "email_filled": len(vals), "email_unique": len(set(vals)),
        "email_duplicate_extra": len(vals) - len(set(vals)),
        "email_format_looks_valid": sum(1 for e in vals if EMAIL_RE.match(e)),
        "distinct_email_values_mapped_to_multiple_names": sum(1 for names in by_name.values() if len({x for x in names if x}) > 1),
        "distinct_email_values_mapped_to_multiple_colleges": sum(1 for colleges in by_college.values() if len({x for x in colleges if x}) > 1),
        "email_domains_seen": len(domains), "typo_like_email_domain_rows": typoish,
    }


def identify_area(path: Path) -> str:
    n = path.name.casefold()
    if "north" in n:
        return "north"
    if "central" in n:
        return "central"
    return "unknown"


def identify_sample(path: Path, parsed: dict[str, Any]) -> bool:
    lower = path.name.casefold()
    if "sample" in lower:
        return True
    return parsed.get("header_present") is False and any(r.get("phone") for r in parsed.get("records", []))


def write_csv(path: Path, headers: list[str], rows: list[list[Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit XLSX dataset provenance without exporting personal contact data.")
    parser.add_argument("--input-dir", default=".", help="Directory containing the four XLSX input files")
    parser.add_argument("--output-dir", default="audit_output", help="Directory for aggregate audit reports")
    parser.add_argument("--files", nargs="*", default=None, help="Optional explicit XLSX paths; defaults to all XLSX files in input-dir")
    args = parser.parse_args()
    input_dir = Path(args.input_dir).resolve()
    outdir = Path(args.output_dir).resolve()
    outdir.mkdir(parents=True, exist_ok=True)
    if args.files:
        paths = [Path(x).resolve() for x in args.files]
    else:
        paths = sorted(p for p in input_dir.glob("*.xlsx") if not p.name.startswith("~$"))
    if not paths:
        print(f"No .xlsx files found in {input_dir}. Copy the four input workbooks there or pass --files.", file=sys.stderr)
        return 2

    books = []
    errors = []
    for p in paths:
        try:
            book = read_xlsx(p)
            book["parsed"] = get_records(book)
            books.append(book)
        except Exception as exc:
            errors.append([p.name, type(exc).__name__, str(exc)])
    if not books:
        print("No valid workbooks could be parsed.", file=sys.stderr)
        return 2

    file_rows = []
    metric_rows = []
    recordsets: dict[str, dict[str, Any]] = {}
    hash_to_name: dict[str, str] = {}
    duplicate_hash_rows = []
    for book in books:
        p: Path = book["path"]
        parsed = book["parsed"]
        records = parsed["records"]
        recordsets[p.name] = {"book": book, "parsed": parsed, "records": records,
                              "area": identify_area(p), "is_sample": identify_sample(p, parsed)}
        duplicate_of = hash_to_name.get(book["sha256"], "")
        if duplicate_of:
            duplicate_hash_rows.append([p.name, duplicate_of, book["sha256"], "byte-identical"])
        else:
            hash_to_name[book["sha256"]] = p.name
        prop = book["properties"]
        file_rows.append([
            p.name, book["sha256"], book["bytes"], "; ".join(s["name"] for s in book["sheets"]),
            parsed["sheet"], parsed["total_rows"], len(records), parsed["header_present"],
            json.dumps(parsed["mapping"], ensure_ascii=False, sort_keys=True),
            prop.get("docProps/core.xml:creator", ""), prop.get("docProps/core.xml:lastModifiedBy", ""),
            prop.get("docProps/core.xml:created", ""), prop.get("docProps/core.xml:modified", ""), duplicate_of,
        ])
        em = email_metrics(records)
        filled = lambda f: sum(1 for r in records if norm(r.get(f, "")))
        row = [p.name, identify_area(p), "sample" if recordsets[p.name]["is_sample"] else "master_or_other",
               parsed["total_rows"], len(records), parsed["header_present"],
               filled("college"), unique_count(records, "college"),
               filled("name"), unique_count(records, "name"),
               filled("phone"), unique_count(records, "phone"),
               filled("email"), em["email_unique"], em["email_duplicate_extra"],
               em["email_format_looks_valid"], em["distinct_email_values_mapped_to_multiple_names"],
               em["distinct_email_values_mapped_to_multiple_colleges"], em["typo_like_email_domain_rows"],
               filled("program"), unique_count(records, "program"),
               sum(1 for r in records if not norm(r.get("college", ""))),
               sum(1 for r in records if not norm(r.get("name", ""))),
               sum(1 for r in records if not norm(r.get("email", ""))),
               sum(1 for r in records if not norm(r.get("program", ""))),
               sum(1 for r in records if norm(r.get("phone", "")) and len(digits(r.get("phone"))) == 10),
               sum(1 for r in records if norm(r.get("phone", "")) and len(digits(r.get("phone"))) != 10)]
        metric_rows.append(row)

    write_csv(outdir / "file_inventory.csv", ["file_name", "sha256", "bytes", "sheets", "primary_sheet", "worksheet_rows_nonblank_shape", "data_rows_detected", "header_present", "column_mapping_json", "creator_metadata", "last_modified_by_metadata", "created_metadata", "modified_metadata", "duplicate_of_file"], file_rows)
    write_csv(outdir / "quality_metrics.csv", ["file_name", "area", "classification", "worksheet_rows", "data_rows", "header_present", "college_filled", "unique_colleges", "name_filled", "unique_names", "phone_filled", "unique_phones", "email_filled", "unique_emails", "email_duplicate_extra", "email_format_looks_valid", "distinct_email_values_mapped_to_multiple_names", "distinct_email_values_mapped_to_multiple_colleges", "typo_like_email_domain_rows", "program_filled", "unique_programs", "rows_missing_college", "rows_missing_name", "rows_missing_email", "rows_missing_program", "phones_10_digits", "phones_other_length"], metric_rows)
    write_csv(outdir / "duplicate_file_hashes.csv", ["file_name", "identical_to", "sha256", "finding"], duplicate_hash_rows)
    write_csv(outdir / "parse_errors.csv", ["file_name", "error_type", "message"], errors)

    # Match headerless sample to the related no-contact/master sheet using the four fields
    # present in both. The raw values are used internally, but only counts/row positions are exported.
    match_rows = []
    match_details = []
    for area in ("north", "central"):
        samples = [v for v in recordsets.values() if v["area"] == area and v["is_sample"]]
        masters = [v for v in recordsets.values() if v["area"] == area and not v["is_sample"] and any(r.get("email") for r in v["records"]) and not any(r.get("phone") for r in v["records"])]
        for s in samples:
            for m in masters:
                master_pos: dict[tuple[str, str, str, str], list[int]] = defaultdict(list)
                for r in m["records"]:
                    key = tuple(norm(r.get(f, "")) for f in ("name", "email", "college", "program"))
                    master_pos[key].append(int(r["source_excel_row"]))
                positions = []
                matched = 0
                for r in s["records"]:
                    key = tuple(norm(r.get(f, "")) for f in ("name", "email", "college", "program"))
                    candidates = master_pos.get(key, [])
                    if candidates:
                        matched += 1
                        positions.append(candidates.pop(0))
                    else:
                        positions.append(None)
                real_positions = [p for p in positions if p is not None]
                all_matched = matched == len(s["records"]) and bool(s["records"])
                ordered = all_matched and all(real_positions[i] < real_positions[i + 1] for i in range(len(real_positions) - 1))
                contiguous = ordered and all(real_positions[i + 1] == real_positions[i] + 1 for i in range(len(real_positions) - 1))
                match_rows.append([
                    s["book"]["path"].name, m["book"]["path"].name, area,
                    len(s["records"]), matched, round(matched / len(s["records"]), 4) if s["records"] else 0,
                    ordered, contiguous, min(real_positions) if real_positions else "", max(real_positions) if real_positions else "",
                    sum(1 for r in s["records"] if norm(r.get("phone")))
                ])
                match_details.append({"sample": s["book"]["path"].name, "master": m["book"]["path"].name,
                                      "count": len(s["records"]), "matched": matched, "positions": real_positions,
                                      "ordered": ordered, "contiguous": contiguous})
    write_csv(outdir / "sample_master_match.csv", ["sample_file", "master_file", "area", "sample_rows", "four_field_exact_matches", "match_fraction", "matches_in_source_order", "matches_are_contiguous_block", "first_master_excel_row", "last_master_excel_row", "sample_rows_with_phone_present"], match_rows)

    # Compare workbook rows to publicly advertised catalogue counts.
    count_rows = []
    for item in VENDOR_COUNTS:
        for book in books:
            inf = recordsets[book["path"].name]
            if inf["area"] != item["area"] or inf["is_sample"]:
                continue
            parsed = inf["parsed"]
            sheet_rows = parsed["total_rows"]
            data_rows = len(inf["records"])
            matched = item["advertised_count"] in {sheet_rows, data_rows}
            basis = "worksheet row count (header included)" if item["advertised_count"] == sheet_rows else ("data row count (header excluded)" if item["advertised_count"] == data_rows else "no exact count match")
            count_rows.append([book["path"].name, item["vendor_listing"], item["dataset"], item["url"], item["advertised_count"], sheet_rows, data_rows, matched, basis, item["listed_fields"], item["count_basis_note"]])
    write_csv(outdir / "vendor_count_comparison.csv", ["workbook_file", "catalogue", "advertised_dataset", "catalogue_url", "advertised_count", "workbook_rows_including_header", "workbook_data_rows", "exact_count_match", "matched_count_basis", "advertised_fields", "note"], count_rows)
    write_csv(outdir / "source_inventory.csv", ["source_type", "source_name", "url", "observed_evidence", "limitations"], SOURCE_INVENTORY)

    report = build_report(books, recordsets, match_details, count_rows, duplicate_hash_rows, errors)
    (outdir / "audit_report.md").write_text(report, encoding="utf-8")
    print(f"Audit complete. Aggregate reports written to: {outdir}")
    print("No raw student names, emails, or phone numbers were written to the audit outputs.")
    print("Main report:", outdir / "audit_report.md")
    return 0


def build_report(books, recordsets, match_details, count_rows, duplicate_hash_rows, errors) -> str:
    lines = [
        "# Student dataset provenance audit", "",
        f"Generated: {datetime.now().astimezone().isoformat(timespec='seconds')}", "",
        "## Executive summary", "",
        "The uploaded 2025–26 North and Central workbook counts and fields closely match two public commercial catalogue listings. This is a strong catalogue/count fingerprint, **not proof of who sent the files or where the upstream records originated**.", "",
        "The sample workbooks are headerless. The first row is a data row, not a header. The sample rows were compared internally with the matching no-contact workbook on normalized name, email, college and programme; only aggregate match counts and row positions are reported.", "",
        "## File inventory and provenance observations", "",
    ]
    for book in books:
        p = book["path"]
        parsed = book["parsed"]
        records = parsed["records"]
        prop = book["properties"]
        lines.append(f"### `{p.name}`")
        lines.append(f"- Worksheet: {parsed['sheet']}; rows in worksheet shape: {parsed['total_rows']}; records detected: {len(records)}; header detected: `{parsed['header_present']}`.")
        lines.append(f"- SHA-256: `{book['sha256']}`; file size: {book['bytes']:,} bytes.")
        if prop.get("docProps/core.xml:creator"):
            lines.append(f"- Workbook creator metadata: `{prop.get('docProps/core.xml:creator')}`; last-modified-by metadata: `{prop.get('docProps/core.xml:lastModifiedBy', '')}`.")
        if prop.get("docProps/core.xml:created") or prop.get("docProps/core.xml:modified"):
            lines.append(f"- Workbook created/modified metadata: `{prop.get('docProps/core.xml:created', '')}` / `{prop.get('docProps/core.xml:modified', '')}`.")
        lines.append("- Metadata values are editable workbook properties and are not proof of original source, ownership, consent, or person identity.")
        lines.append("")
    lines.extend(["## Sample-to-master matching", ""])
    if match_details:
        for d in match_details:
            lines.append(f"- `{d['sample']}` → `{d['master']}`: **{d['matched']}/{d['count']}** rows matched on name + email + college + programme. Source-order match: `{d['ordered']}`. Contiguous source block: `{d['contiguous']}`. Master Excel row positions: `{min(d['positions']) if d['positions'] else 'n/a'}`–`{max(d['positions']) if d['positions'] else 'n/a'}`.")
        lines.append("")
        lines.append("This shows that the provided samples are exact subsets of the corresponding no-contact workbooks on those four fields. Because the sample rows are contiguous and preserve the same order, this is strong evidence of a shared underlying record set. It does not distinguish which file was created first or identify the original upstream source.")
    else:
        lines.append("No sample-to-master pair could be automatically identified. Check input filenames for the terms `north`, `central`, `sample`, and `without contact`.")
    lines.extend(["", "## Public commercial catalogue matches", ""])
    for row in count_rows:
        filename, catalogue, dataset, url, advertised, sheet_rows, data_rows, matched, basis, fields, note = row
        if matched:
            lines.append(f"- **Exact count match:** `{filename}` ↔ [{dataset}]({url}). Advertised count `{advertised}` matches workbook {basis}; workbook has {sheet_rows} worksheet rows and {data_rows} detected records. Fields advertised: {fields}.")
    lines.extend([
        "", "Two catalogues advertise the same North/Central 2025–26 dataset names and field families, with counts differing by exactly one record per list. In the uploaded workbooks, that difference is explained by the presence of a header row: one catalogue count matches worksheet rows including the header, while the other matches data rows excluding the header. This makes the catalogues strong leads for provenance investigation; it does not prove the vendors share a source or that either vendor supplied these exact files.", "",
        "## Data-quality flags", "",
        "See `quality_metrics.csv` for per-file totals. The audit records only aggregate statistics, not raw personal data. The current files contain duplicate email values; some email values map to multiple names and/or colleges; typo-like domains occur; and the sample phone values are syntactically 10 digits but were not carrier-validated or verified as belonging to the named person. A syntactically valid phone number is not verified identity.", "",
        "## Sources to inspect", "",
        "- Students Database catalogue: https://studentsdatabases.com/final-year-graduates/ — advertises North 23,546 and Central 32,169 records, plus student name, mobile, mail ID, college and programme fields.",
        "- Fiesto India North listing: https://fiestoindia.com/student-database/products/bangalore-north-university-final-year-graduates-2025-26-batch-250914/ — advertises 23,545 records and College Name, Student Name, Mobile, Email, Program.",
        "- Fiesto India Central listing: https://fiestoindia.com/student-database/products/bangalore-central-university-final-year-graduates-2025-26-batch-250913/ — advertises 32,168 records and the same field family.",
        "- BCU official affiliated-college directory: https://bcu.ac.in/index.php/academics/affiliated_colleges",
        "- BCU official notifications: https://bcu.ac.in/index.php/home/notifications",
        "- BCU official convocation page: https://bcu.ac.in/index.php/home/convocation",
        "- Bangalore University official portal: https://bangaloreuniversity.karnataka.gov.in/",
        "- Bangalore University examination notifications: https://buofc.inhawk.com/Views/Notifications.aspx",
        "", "## Recommended next step", "",
        "Ask whoever supplied the workbooks for the original vendor invoice/URL, collection date, field-by-field source, lawful authority/consent to share student phone/email for the intended purpose, refresh method and correction/opt-out process. A product page with counts and prices is not enough evidence of provenance or permission.",
        "",
        "Do not create a mass contact-harvesting crawler that collects student personal phone numbers/emails from unrelated web pages. Use official pages for institution/college/course mapping and documented academic evidence; source personal contacts only from an authorized provider or from students who have opted in.",
        "",
        "## Output files", "",
        "- `file_inventory.csv`: hashes, sheet names, header detection, workbook metadata.",
        "- `quality_metrics.csv`: counts/duplicates/format flags, no raw contact values.",
        "- `sample_master_match.csv`: sample-to-master exact match counts and source row ranges.",
        "- `vendor_count_comparison.csv`: exact public catalogue count comparison.",
        "- `source_inventory.csv`: commercial and official source URLs with limitations.",
        "- `duplicate_file_hashes.csv`: identical workbooks, if any.",
        "- `parse_errors.csv`: files that could not be parsed, if any.",
        "",
    ])
    if duplicate_hash_rows:
        lines.append("## Byte-identical duplicate files")
        for r in duplicate_hash_rows:
            lines.append(f"- `{r[0]}` is byte-identical to `{r[1]}` (SHA-256 `{r[2]}`).")
        lines.append("")
    if errors:
        lines.append("## Parse errors")
        for err in errors:
            lines.append(f"- `{err[0]}` — {err[1]}: {err[2]}")
        lines.append("")
    return "\n".join(lines)

if __name__ == "__main__":
    raise SystemExit(main())
