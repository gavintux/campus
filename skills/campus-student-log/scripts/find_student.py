#!/usr/bin/env python3
"""Search existing student notes in an Obsidian Campus Vault by code, name, or alias."""

from __future__ import annotations

import argparse
import json
import re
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


def main() -> int:
    parser = argparse.ArgumentParser(description="Find student notes in Campus Vault.")
    parser.add_argument("--vault", required=True, help="Path to Obsidian Vault root")
    parser.add_argument("--query", default="", help="Student code, name, or alias to search")
    parser.add_argument("--class-filter", default="", help="Optional class substring filter")
    args = parser.parse_args()

    vault = Path(args.vault).expanduser().resolve()
    students_root = vault / "02領域" / "學生檔案"
    if not students_root.exists():
        print(json.dumps({"matches": [], "note": "02領域/學生檔案 does not exist yet"}, ensure_ascii=False))
        return 0

    q = args.query.strip().lower()
    class_filter = args.class_filter.strip().lower()
    matches = []

    for md in sorted(students_root.rglob("*.md")):
        if "Template" in md.name:
            continue
        fm = parse_simple_frontmatter(md.read_text(encoding="utf-8"))
        code = str(fm.get("student_code", ""))
        class_ref = str(fm.get("class_ref", ""))
        aliases = fm.get("aliases", [])
        if not isinstance(aliases, list):
            aliases = [str(aliases)] if aliases else []

        if class_filter and class_filter not in class_ref.lower() and class_filter not in str(md.parent.name).lower():
            continue

        haystacks = [md.stem.lower(), code.lower(), *(a.lower() for a in aliases)]
        score = 0
        if not q:
            score = 1
        elif q == code.lower() or q == md.stem.lower() or any(q == a.lower() for a in aliases):
            score = 100
        elif any(q in h for h in haystacks):
            score = 60

        if score > 0:
            matches.append({
                "score": score,
                "path": str(md.relative_to(vault)),
                "stem": md.stem,
                "student_code": code,
                "aliases": aliases,
                "class_ref": class_ref,
                "care_level": fm.get("care_level", "normal"),
                "last": fm.get("last", ""),
                "last_parent_contact": fm.get("last_parent_contact", ""),
                "guardian": fm.get("guardian", ""),
            })

    matches.sort(key=lambda item: (-item["score"], item["student_code"], item["stem"]))
    print(json.dumps({"query": args.query, "count": len(matches), "matches": matches}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
