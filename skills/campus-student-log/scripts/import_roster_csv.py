#!/usr/bin/env python3
"""Batch import elementary school student roster CSV into an Obsidian Campus Vault.

Pure Python 3 standard library implementation:
- Reads optional defaults (privacy_mode, school_year) from TeacherProfile.
- Checks existing student notes by student_code to guarantee idempotency (never overwrites).
- Supports --dry-run preview and --sync-profile to update the voice-calibration table.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import re
import sys
from pathlib import Path
from typing import Any


def parse_simple_frontmatter(text: str) -> dict[str, Any]:
    """Extract simple scalar and list values from YAML frontmatter without external deps."""
    if not text.startswith("---"):
        return {}
    parts = text.split("---", 2)
    if len(parts) < 3:
        return {}
    fm_lines = parts[1].splitlines()
    data: dict[str, Any] = {}
    current_key: str | None = None
    for raw in fm_lines:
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
            if val == "[]":
                data[key] = []
                current_key = key
            elif val == "":
                data[key] = []
                current_key = key
            else:
                # Strip trailing inline YAML comment if unquoted
                if not (val.startswith('"') or val.startswith("'")):
                    val = re.sub(r"\s+#.*$", "", val).strip()
                data[key] = val.strip('"').strip("'")
                current_key = key
    return data


def load_teacher_profile(vault: Path) -> dict[str, Any]:
    profile_path = vault / "02領域" / "AboutMe" / "Context" / "我的教師檔案.md"
    if not profile_path.exists():
        return {}
    return parse_simple_frontmatter(profile_path.read_text(encoding="utf-8"))


def scan_existing_student_codes(students_root: Path) -> dict[str, Path]:
    existing: dict[str, Path] = {}
    if not students_root.exists():
        return existing
    for md in students_root.rglob("*.md"):
        if "Template" in md.name:
            continue
        fm = parse_simple_frontmatter(md.read_text(encoding="utf-8"))
        code = str(fm.get("student_code", "")).strip()
        if code:
            existing[code] = md
    return existing


def split_pipe(value: str) -> list[str]:
    if not value:
        return []
    return [item.strip() for item in re.split(r"[|、,，;；]", value) if item.strip()]


def sanitize_filename(name: str) -> str:
    return re.sub(r'[\\/:*?"<>|]', "_", name).strip()


def yaml_list_block(items: list[str], wikilink: bool = False) -> str:
    if not items:
        return "[]"
    lines = []
    for item in items:
        clean = item.strip()
        if wikilink and not (clean.startswith("[[") and clean.endswith("]]")):
            clean = f"[[{clean}]]"
        escaped = clean.replace('"', '\\"')
        lines.append(f'  - "{escaped}"')
    return "\n" + "\n".join(lines)


def build_student_markdown(
    row: dict[str, str],
    today: str,
    school_year: str,
    privacy_mode: str,
) -> tuple[str, str]:
    code = (row.get("student_code") or "").strip()
    name = (row.get("name") or "").strip()
    class_name = (row.get("class_name") or "").strip()
    aliases = split_pipe(row.get("aliases") or "")
    guardian = (row.get("guardian") or "").strip()
    guardian_channel = (row.get("guardian_channel") or "").strip()
    care_level = (row.get("care_level") or "normal").strip() or "normal"
    strengths = split_pipe(row.get("strengths") or "")
    learning_style = (row.get("learning_style") or "").strip()
    description = (row.get("description") or "").strip()

    if privacy_mode == "code_name":
        display_title = code
        filename = f"{sanitize_filename(code)}.md"
        # In code_name mode, avoid writing real names into aliases or guardian names
        out_aliases: list[str] = []
        out_guardian = guardian.split("（")[0].split("(")[0].strip() if guardian else ""
    else:
        display_title = f"{code}_{name}" if code and name else (name or code)
        filename = f"{sanitize_filename(display_title)}.md"
        out_aliases = aliases
        out_guardian = guardian

    class_ref = f"[[{class_name}]]" if class_name and not class_name.startswith("[[") else class_name

    aliases_yaml = yaml_list_block(out_aliases, wikilink=False)
    strengths_yaml = yaml_list_block(strengths, wikilink=True)
    strengths_inline = "、".join(f"[[{s}]]" for s in strengths) if strengths else ""

    esc = lambda s: s.replace('"', '\\"')

    content = f"""---
categories:
  - "[[People]]"
  - "[[Students]]"
created: {today}
updated: {today}
student_code: "{esc(code)}"
aliases: {aliases_yaml}
class_ref: "{esc(class_ref)}"
school_years:
  - "{esc(school_year)}"
care_level: {care_level}
strengths: {strengths_yaml}
learning_style: "{esc(learning_style)}"
guardian: "{esc(out_guardian)}"
guardian_channel: "{esc(guardian_channel)}"
last: ""
last_parent_contact: ""
interaction_dates: []
cover: ""
status: active
description: "{esc(description)}"
related: []
tags:
  - campus/student
---

# {display_title}

## 優勢亮點與激勵密碼
- **特質與亮點**：{strengths_inline}
- **興趣線索**：
- **最有效的肯定／安撫方式**：
- **需留意的敏感點或鷹架需求**：

## 學習與成長微目標（師生共訂）
- [ ] **本階段微目標**：

## 觀察、晤談與親師時間軸
> 紀錄標記建議：`[亮點]` `[學習]` `[人際]` `[情緒]` `[師生晤談]` `[親師]`（僅寫客觀事實、亮點與行動，不情緒貼標籤）

- **{today}｜[建檔]**：由班級名冊批次建立學生縱貫檔案。

## 階段成長畫像與評語留存
> 期中／期末由 `campus-student-insight` 彙整回寫，保留跨學期成長軌跡。

### {school_year} 階段小結
- **具體成長證據**：
- **給孩子的自我覺察對話重點**：
- **期末評語留存**：
"""
    return filename, content


def sync_profile_calibration_table(vault: Path, rows: list[dict[str, str]], privacy_mode: str) -> bool:
    if privacy_mode == "code_name":
        return False
    profile_path = vault / "02領域" / "AboutMe" / "Context" / "我的教師檔案.md"
    if not profile_path.exists():
        return False
    text = profile_path.read_text(encoding="utf-8")
    existing_codes = set(re.findall(r"^\|\s*([A-Za-z0-9\-_]+)\s*\|", text, flags=re.MULTILINE))
    new_lines = []
    for row in rows:
        code = (row.get("student_code") or "").strip()
        name = (row.get("name") or "").strip()
        if not code or not name or code in existing_codes:
            continue
        aliases = split_pipe(row.get("aliases") or "")
        short_alias = aliases[0] if aliases else ""
        homophones = "、".join(aliases[1:]) if len(aliases) > 1 else ""
        new_lines.append(f"| {code} | {name} | {short_alias} | {homophones} |")
    if not new_lines:
        return False
    if not text.endswith("\n"):
        text += "\n"
    text += "\n".join(new_lines) + "\n"
    profile_path.write_text(text, encoding="utf-8")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Batch import student roster CSV into Obsidian Campus Vault.")
    parser.add_argument("--vault", required=True, help="Path to Obsidian Vault root")
    parser.add_argument("--csv", required=True, help="Path to UTF-8 CSV roster file")
    parser.add_argument("--school-year", default="", help="Override school year (e.g., 115-1)")
    parser.add_argument("--privacy-mode", choices=["real_name", "code_name"], default="", help="Override privacy mode")
    parser.add_argument("--sync-profile", action="store_true", help="Append new students to TeacherProfile calibration table")
    parser.add_argument("--dry-run", action="store_true", help="Preview actions without writing files")
    args = parser.parse_args()

    vault = Path(args.vault).expanduser().resolve()
    csv_path = Path(args.csv).expanduser().resolve()
    if not csv_path.exists():
        print(json.dumps({"error": f"CSV file not found: {csv_path}"}, ensure_ascii=False))
        return 1

    profile = load_teacher_profile(vault)
    school_year = args.school_year or str(profile.get("school_year") or "115-1")
    privacy_mode = args.privacy_mode or str(profile.get("privacy_mode") or "real_name")
    today = dt.date.today().isoformat()

    students_root = vault / "02領域" / "學生檔案"
    existing = scan_existing_student_codes(students_root)

    created_items = []
    skipped_items = []
    invalid_items = []
    imported_rows = []

    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for idx, row in enumerate(reader, start=2):
            code = (row.get("student_code") or "").strip()
            name = (row.get("name") or "").strip()
            class_name = (row.get("class_name") or "未分班").strip() or "未分班"
            if not code:
                invalid_items.append({"line": idx, "reason": "missing student_code"})
                continue
            if privacy_mode == "real_name" and not name:
                invalid_items.append({"line": idx, "student_code": code, "reason": "missing name in real_name mode"})
                continue
            if code in existing:
                skipped_items.append({
                    "student_code": code,
                    "existing_path": str(existing[code].relative_to(vault)),
                    "reason": "already_exists",
                })
                continue

            filename, content = build_student_markdown(row, today, school_year, privacy_mode)
            target_dir = students_root / sanitize_filename(class_name)
            target_path = target_dir / filename

            if not args.dry_run:
                target_dir.mkdir(parents=True, exist_ok=True)
                target_path.write_text(content, encoding="utf-8")

            created_items.append({
                "student_code": code,
                "target_path": str(target_path.relative_to(vault)),
                "class_name": class_name,
            })
            imported_rows.append(row)

    profile_synced = False
    if args.sync_profile and not args.dry_run and imported_rows:
        profile_synced = sync_profile_calibration_table(vault, imported_rows, privacy_mode)

    result = {
        "dry_run": args.dry_run,
        "vault": str(vault),
        "school_year": school_year,
        "privacy_mode": privacy_mode,
        "created_count": len(created_items),
        "skipped_count": len(skipped_items),
        "invalid_count": len(invalid_items),
        "profile_synced": profile_synced,
        "created": created_items,
        "skipped": skipped_items,
        "invalid": invalid_items,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
