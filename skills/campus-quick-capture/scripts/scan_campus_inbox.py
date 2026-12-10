#!/usr/bin/env python3
"""Scan 00inbox/campus/ notes, build entity index for voice calibration, and archive processed notes.

Pure Python 3 standard library implementation.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import shutil
import sys
from pathlib import Path
from typing import Any


def parse_simple_frontmatter(text: str) -> dict[str, Any]:
    if not text.startswith("---"):
        return {}
    parts = text.split("---", 2)
    if len(parts) < 3:
        return {}
    data: dict[str, Any] = {}
    current_key: str | None = None
    for raw in parts[1].splitlines():
        line = raw.rstrip()
        if not line or line.lstrip().startswith("#"):
            continue
        if re.match(r"^\s+-\s+", line) and current_key:
            val = re.sub(r"^\s+-\s+", "", line).strip().strip('"').strip("'")
            if not isinstance(data.get(current_key), list):
                data[current_key] = []
            data[current_key].append(val)
            continue
        if ":" in line:
            key, val = line.split(":", 1)
            key = key.strip()
            val = val.strip()
            if val in ("[]", ""):
                data[key] = []
            else:
                if not (val.startswith('"') or val.startswith("'")):
                    val = re.sub(r"\s+#.*$", "", val).strip()
                data[key] = val.strip('"').strip("'")
            current_key = key
    return data


def load_teacher_profile(vault: Path) -> dict[str, Any]:
    profile_path = vault / "02領域" / "AboutMe" / "Context" / "我的教師檔案.md"
    if not profile_path.exists():
        return {"exists": False, "role_mode": "homeroom", "privacy_mode": "real_name", "calibration_rows": []}
    text = profile_path.read_text(encoding="utf-8")
    fm = parse_simple_frontmatter(text)
    calibration_rows = []
    for line in text.splitlines():
        if line.startswith("|") and "---" not in line and "座號代號" not in line:
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) >= 4 and re.match(r"^[A-Za-z0-9\-_]+$", cells[0]):
                calibration_rows.append({
                    "student_code": cells[0],
                    "name": cells[1],
                    "nickname": cells[2],
                    "homophones": cells[3],
                })
    return {
        "exists": True,
        "path": str(profile_path.relative_to(vault)),
        "role_mode": fm.get("role_mode", "homeroom"),
        "privacy_mode": fm.get("privacy_mode", "real_name"),
        "school_year": fm.get("school_year", ""),
        "homeroom_class": fm.get("homeroom_class", ""),
        "teaching_classes": fm.get("teaching_classes", []),
        "subjects": fm.get("subjects", []),
        "calibration_rows": calibration_rows,
    }


def build_entity_index(vault: Path) -> dict[str, Any]:
    students = []
    students_root = vault / "02領域" / "學生檔案"
    if students_root.exists():
        for md in sorted(students_root.rglob("*.md")):
            if "Template" in md.name:
                continue
            fm = parse_simple_frontmatter(md.read_text(encoding="utf-8"))
            students.append({
                "path": str(md.relative_to(vault)),
                "stem": md.stem,
                "student_code": fm.get("student_code", ""),
                "aliases": fm.get("aliases", []),
                "class_ref": fm.get("class_ref", ""),
            })

    classes = []
    classes_root = vault / "02領域" / "班級經營"
    if classes_root.exists():
        for md in sorted(classes_root.rglob("*.md")):
            if "Template" in md.name:
                continue
            fm = parse_simple_frontmatter(md.read_text(encoding="utf-8"))
            classes.append({
                "path": str(md.relative_to(vault)),
                "stem": md.stem,
                "class_name": fm.get("class_name", ""),
                "role": fm.get("role", ""),
            })

    lessons = []
    # Support both 01專案/*備課教案 and 02領域/備課教案
    lesson_dirs = [p for p in [vault / "01專案", vault / "02領域"] if p.exists()]
    seen_lessons: set[Path] = set()
    for base in lesson_dirs:
        for md in sorted(base.rglob("*.md")):
            if "Template" in md.name or md in seen_lessons:
                continue
            fm = parse_simple_frontmatter(md.read_text(encoding="utf-8"))
            cats = fm.get("categories", [])
            if isinstance(cats, list) and any("Lessons" in str(c) for c in cats):
                seen_lessons.add(md)
                lessons.append({
                    "path": str(md.relative_to(vault)),
                    "stem": md.stem,
                    "subject": fm.get("subject", ""),
                    "unit": fm.get("unit", ""),
                    "status": fm.get("status", ""),
                })

    return {"students": students, "classes": classes, "lessons": lessons}


def infer_note_date(md: Path, fm: dict[str, Any]) -> str:
    created = str(fm.get("created", "")).strip()
    if re.match(r"^\d{4}-\d{2}-\d{2}$", created):
        return created
    m = re.search(r"(\d{4}-\d{2}-\d{2})", md.name)
    if m:
        return m.group(1)
    return dt.date.fromtimestamp(md.stat().st_mtime).isoformat()


def scan_inbox(vault: Path, target_date: str) -> list[dict[str, Any]]:
    inbox_dir = vault / "00inbox" / "campus"
    if not inbox_dir.exists():
        return []
    notes = []
    for md in sorted(inbox_dir.glob("*.md")):
        if "Template" in md.name:
            continue
        text = md.read_text(encoding="utf-8")
        fm = parse_simple_frontmatter(text)
        note_date = infer_note_date(md, fm)
        if target_date and note_date != target_date:
            continue
        notes.append({
            "path": str(md.relative_to(vault)),
            "name": md.name,
            "date": note_date,
            "content": text,
        })
    return notes


def archive_files(vault: Path, rel_paths: list[str]) -> list[dict[str, str]]:
    archived = []
    for rel in rel_paths:
        src = (vault / rel).resolve()
        try:
            src.relative_to(vault)
        except ValueError:
            archived.append({"source": rel, "status": "error", "reason": "path_outside_vault"})
            continue
        if not src.exists():
            archived.append({"source": rel, "status": "skipped", "reason": "not_found"})
            continue
        text = src.read_text(encoding="utf-8")
        note_date = infer_note_date(src, parse_simple_frontmatter(text))
        ym = note_date[:7]
        dest_dir = vault / "00inbox" / "_archive" / "campus" / ym
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest = dest_dir / src.name
        if dest.exists():
            stamp = dt.datetime.now().strftime("%H%M%S")
            dest = dest_dir / f"{src.stem}_{stamp}{src.suffix}"
        shutil.move(str(src), str(dest))
        archived.append({
            "source": rel,
            "destination": str(dest.relative_to(vault)),
            "status": "archived",
        })
    return archived


def main() -> int:
    parser = argparse.ArgumentParser(description="Scan 00inbox/campus/ or archive processed capture notes.")
    parser.add_argument("--vault", required=True, help="Path to Obsidian Vault root")
    parser.add_argument("--date", default="", help="Optional YYYY-MM-DD filter")
    parser.add_argument("--index-only", action="store_true", help="Only output teacher_profile and entity_index")
    parser.add_argument("--archive", nargs="*", help="Relative vault paths of processed inbox notes to archive")
    args = parser.parse_args()

    vault = Path(args.vault).expanduser().resolve()

    if args.archive:
        results = archive_files(vault, args.archive)
        print(json.dumps({"archived": results}, ensure_ascii=False, indent=2))
        return 0

    output = {
        "vault": str(vault),
        "date_filter": args.date or None,
        "teacher_profile": load_teacher_profile(vault),
        "entity_index": build_entity_index(vault),
        "pending_notes": [] if args.index_only else scan_inbox(vault, args.date),
    }
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
