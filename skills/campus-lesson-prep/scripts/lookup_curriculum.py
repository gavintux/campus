#!/usr/bin/env python3
"""Query Taiwan MOE 108 Elementary Curriculum JSON indexes and optional local Course Handbooks.

Pure Python 3 standard library implementation:
- Zero-hallucination verbatim lookup of General Core Competencies, Subject Core Competencies (-E-),
  Learning Performance, Learning Content (filtered accurately by grade/stage I/II/III), and
  19 Integrated Issues (elementary E items).
- Optionally searches local Course Handbook Markdown files (via --handbook-dir, CAMPUS_CURRICULUM_DIR,
  or vault 03資料/課綱與教材/) for unit-specific teaching tips and student misconceptions.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

CURRICULUM_DIR = Path(__file__).resolve().parent.parent / "references" / "curriculum"


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def find_subject_file(subject_query: str) -> tuple[Path | None, dict[str, Any] | None]:
    q = subject_query.strip().lower()
    if not q:
        return None, None
    for p in sorted(CURRICULUM_DIR.glob("*.json")):
        if p.name in ("manifest.json", "general_core.json", "issues_19.json"):
            continue
        data = load_json(p)
        aliases = [data.get("subject_key", ""), data.get("subject", ""), data.get("domain", ""), *data.get("aliases", [])]
        if any(q == str(a).lower() for a in aliases):
            return p, data
    for p in sorted(CURRICULUM_DIR.glob("*.json")):
        if p.name in ("manifest.json", "general_core.json", "issues_19.json"):
            continue
        data = load_json(p)
        aliases = [data.get("subject_key", ""), data.get("subject", ""), data.get("domain", ""), *data.get("aliases", [])]
        if any(q in str(a).lower() or str(a).lower() in q for a in aliases if a):
            return p, data
    return None, None


def tokenize_query(query: str) -> list[str]:
    if not query.strip():
        return []
    parts = [t.strip() for t in re.split(r"[\s,，、/／;；]+", query) if t.strip()]
    tokens: list[str] = []
    for p in parts:
        tokens.append(p)
        # Add CJK bigrams for longer Chinese phrases so "分數除法" also matches "分數乘法和除法"
        if len(p) >= 4 and re.fullmatch(r"[\u4e00-\u9fff]+", p):
            for i in range(0, len(p) - 1, 2):
                bg = p[i : i + 2]
                if len(bg) == 2 and bg not in tokens:
                    tokens.append(bg)
    return tokens


def score_text(text: str, code: str, tokens: list[str]) -> int:
    if not tokens:
        return 1
    hay = f"{code} {text}".lower()
    score = 0
    for idx, tok in enumerate(tokens):
        tl = tok.lower()
        if tl == code.lower():
            score += 100
        elif tl in hay:
            # Primary tokens weigh more than auto-generated bigrams
            score += 20 if idx == 0 else 10
    return score


def filter_and_rank(
    items: list[dict[str, Any]],
    grade: int | None,
    tokens: list[str],
    top: int,
    exact_code: str = "",
) -> list[dict[str, Any]]:
    ec = exact_code.strip().lower()
    scored = []
    for item in items:
        code = str(item.get("code", ""))
        if ec and code.lower() != ec and code.lstrip("◎*").lower() != ec:
            continue
        grades = item.get("grades")
        if grade and grades and grade not in grades:
            continue
        text = str(item.get("text", ""))
        sc = 100 if ec else score_text(text, code, tokens)
        if sc > 0:
            scored.append((sc, item))
    scored.sort(key=lambda pair: (-pair[0], str(pair[1].get("code", ""))))
    return [pair[1] for pair in scored[:top]]


def resolve_handbook_dir(cli_dir: str, vault_dir: str) -> Path | None:
    candidates: list[Path] = []
    if cli_dir:
        candidates.append(Path(cli_dir).expanduser())
    env_dir = os.environ.get("CAMPUS_CURRICULUM_DIR", "").strip()
    if env_dir:
        candidates.append(Path(env_dir).expanduser())
    if vault_dir:
        v = Path(vault_dir).expanduser()
        candidates.append(v / "03資料" / "課綱與教材" / "108課綱")
        candidates.append(v / "03資料" / "課綱與教材")
    candidates.append(Path.home() / "Documents" / "部定課程" / "markdown")
    for c in candidates:
        if c.exists() and c.is_dir():
            return c
    return None


def search_handbook_excerpts(handbook_path: Path, tokens: list[str], max_excerpts: int = 3) -> list[dict[str, Any]]:
    if not handbook_path.exists() or not tokens:
        return []
    try:
        lines = handbook_path.read_text(encoding="utf-8", errors="ignore").splitlines()
    except OSError:
        return []

    hits: list[tuple[int, int]] = []
    primary = [t.lower() for t in tokens[:4]]
    for idx, line in enumerate(lines):
        if idx < 40:
            continue
        low = line.lower()
        if not low.strip() or low.strip().startswith("| ---"):
            continue
        sc = sum(10 for t in primary if t in low)
        if sc >= 10:
            # Boost elementary/teaching keywords
            if any(k in line for k in ("國小", "國民小學", "迷思", "教學", "評量", "示例", "活動", "年級")):
                sc += 5
            hits.append((sc, idx))

    hits.sort(key=lambda h: (-h[0], h[1]))
    chosen_lines: list[int] = []
    excerpts = []
    for sc, idx in hits:
        if any(abs(idx - c) < 15 for c in chosen_lines):
            continue
        chosen_lines.append(idx)
        window = "\n".join(l.strip() for l in lines[max(0, idx - 2) : min(len(lines), idx + 6)] if l.strip())
        if len(window) > 420:
            window = window[:420] + "…"
        excerpts.append({
            "line": idx + 1,
            "score": sc,
            "excerpt": window,
        })
        if len(excerpts) >= max_excerpts:
            break
    return excerpts


def build_single_subject_result(
    subj_data: dict[str, Any],
    grade: int | None,
    tokens: list[str],
    top: int,
    exact_code: str,
    hb_dir: Path | None,
    warnings: list[str],
) -> tuple[dict[str, Any], set[str]]:
    if grade and grade not in subj_data.get("grades", [1, 2, 3, 4, 5, 6]):
        if grade <= 2 and subj_data["subject_key"] in ("science", "social", "arts", "english", "tech_info_elem"):
            warnings.append(
                f"國小 {grade} 年級部定課程未單獨開設「{subj_data['subject']}」（自然、社會、藝術於低年級統整為《生活課程》）。"
            )
    core_all = subj_data.get("core_competencies", [])
    if exact_code:
        core_matched = [c for c in core_all if c["code"].lower() == exact_code.lower()]
    elif tokens:
        core_ranked = filter_and_rank(core_all, None, tokens, top=4)
        core_matched = core_ranked if core_ranked else core_all[:4]
    else:
        core_matched = core_all
    gen_codes = {c.get("general_code") for c in core_matched if c.get("general_code")}

    entry: dict[str, Any] = {
        "subject": {
            "key": subj_data["subject_key"],
            "domain": subj_data["domain"],
            "name": subj_data["subject"],
            "source_guideline": subj_data["source_guideline"],
        },
        "subject_core_competencies": core_matched,
        "learning_performance": filter_and_rank(
            subj_data.get("learning_performance", []),
            grade,
            tokens,
            top=top,
            exact_code=exact_code,
        ),
        "learning_content": filter_and_rank(
            subj_data.get("learning_content", []),
            grade,
            tokens,
            top=top,
            exact_code=exact_code,
        ),
    }
    hb_name = subj_data.get("source_handbook", "")
    if hb_dir and hb_name and tokens:
        hb_path = hb_dir / hb_name
        excerpts = search_handbook_excerpts(hb_path, tokens, max_excerpts=2)
        if excerpts:
            entry["handbook_excerpts"] = {
                "source": str(hb_path),
                "matches": excerpts,
            }
    return entry, gen_codes


def main() -> int:
    parser = argparse.ArgumentParser(description="Lookup Taiwan MOE 108 Elementary Curriculum codes & verbatim text.")
    parser.add_argument("--subject", default="", help="Single subject name or alias (e.g., 數學, 國語, 自然, 資訊)")
    parser.add_argument(
        "--subjects",
        default="",
        help="Comma/space-separated cross-domain subjects for school-based courses (e.g., '社會,國語,資訊')",
    )
    parser.add_argument("--grade", type=int, choices=[1, 2, 3, 4, 5, 6], default=None, help="Elementary grade 1-6")
    parser.add_argument("--query", default="", help="Topic keywords (e.g., '分數 除法')")
    parser.add_argument("--code", default="", help="Exact curriculum code lookup (e.g., 'n-III-6' or 'N-5-5')")
    parser.add_argument("--issues", default="", help="Optional integrated issue keywords (e.g., '閱讀 環境')")
    parser.add_argument("--top", type=int, default=8, help="Max items per category")
    parser.add_argument("--handbook-dir", default="", help="Optional path to local MOE handbook Markdown directory")
    parser.add_argument("--vault", default="", help="Optional Obsidian vault path to auto-detect 03資料/課綱與教材/")
    parser.add_argument("--list-subjects", action="store_true", help="List available elementary subjects")
    args = parser.parse_args()

    if not CURRICULUM_DIR.exists():
        print(json.dumps({"error": f"Curriculum directory not found: {CURRICULUM_DIR}"}, ensure_ascii=False))
        return 1

    if args.list_subjects:
        manifest = load_json(CURRICULUM_DIR / "manifest.json")
        print(json.dumps(manifest, ensure_ascii=False, indent=2))
        return 0

    general = load_json(CURRICULUM_DIR / "general_core.json")
    issues_data = load_json(CURRICULUM_DIR / "issues_19.json")

    stage_info = None
    if args.grade:
        sk = "I" if args.grade <= 2 else ("II" if args.grade <= 4 else "III")
        stage_info = {"stage": sk, **general["stages"][sk], "grade": args.grade}

    result: dict[str, Any] = {
        "query": args.query,
        "grade_stage": stage_info,
        "warnings": [],
    }

    tokens = tokenize_query(args.query)
    hb_dir = resolve_handbook_dir(args.handbook_dir, args.vault)

    # Cross-domain multi-subject lookup (for school-based / elastic learning courses)
    if args.subjects.strip():
        req_subjects = [s.strip() for s in re.split(r"[,，、/\s]+", args.subjects) if s.strip()]
        cross_results = []
        merged_gen_codes: set[str] = set()
        per_subj_top = min(args.top, 5)
        for req in req_subjects:
            _, sdata = find_subject_file(req)
            if not sdata:
                result["warnings"].append(f"找不到科目「{req}」，請用 --list-subjects 查看支援科目。")
                continue
            entry, gcodes = build_single_subject_result(
                sdata, args.grade, tokens, per_subj_top, args.code, hb_dir, result["warnings"]
            )
            cross_results.append(entry)
            merged_gen_codes |= gcodes
        result["mode"] = "cross_domain"
        result["general_core_competencies"] = [
            g for g in general["core_competencies"] if (not merged_gen_codes or g["code"] in merged_gen_codes)
        ]
        result["cross_domain_results"] = cross_results
    else:
        # Single subject lookup (backward compatible)
        _, subj_data = find_subject_file(args.subject)
        if args.subject and not subj_data:
            result["warnings"].append(f"找不到科目「{args.subject}」，請用 --list-subjects 查看支援科目。")
        elif subj_data:
            entry, gen_codes = build_single_subject_result(
                subj_data, args.grade, tokens, args.top, args.code, hb_dir, result["warnings"]
            )
            result.update(entry)
            result["general_core_competencies"] = [
                g for g in general["core_competencies"] if (not gen_codes or g["code"] in gen_codes)
            ]
        else:
            result["general_core_competencies"] = general["core_competencies"]

    # Integrated 19 issues lookup
    issue_tokens = tokenize_query(args.issues or args.query)
    matched_issues = []
    if issue_tokens:
        for grp in issues_data.get("issues", []):
            grp_boost = 15 if any(t in grp["issue"] for t in issue_tokens) else 0
            for item in grp.get("items", []):
                sc = grp_boost + score_text(item["text"], item["code"], issue_tokens)
                if sc >= 10:
                    matched_issues.append((sc, {"issue": grp["issue"], **item}))
        matched_issues.sort(key=lambda x: (-x[0], x[1]["code"]))
        result["integrated_issues"] = [x[1] for x in matched_issues[: min(args.top, 6)]]

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
