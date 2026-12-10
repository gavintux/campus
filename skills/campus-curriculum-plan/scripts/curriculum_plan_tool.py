#!/usr/bin/env python3
"""Annual Taiwan Elementary School Curriculum Plan Manager (Scan, Import, Validate, Rollover, Export).

Pure Python 3 standard library implementation:
- School-agnostic `scan-folder` auto-detects any school's curriculum plan Markdown folder
  (vision, period allocation table, elastic allocation table, elastic course plans, domain schedules,
  statutory plans), ignores duplicate `(1).md` files, and extracts Grade 1-6 weekly periods
  (including half-periods like 0.5 / 1.5 / 2.5) without hardcoding any school-specific names.
- Enforces MOE 108 General Guidelines (Table 4) statutory weekly periods for Grades 1-6.
- Supports dynamic per-school `course_axis`, floating-point `weekly_periods` + `semester_periods`,
  and category-aware validation across all 4 MOE elastic learning categories.
- Rolls plans over to the next academic year and exports submission bundles (Markdown + CSV)
  plus standalone RWD public-notice HTML pages.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import html
import json
import re
import sys
from pathlib import Path
from typing import Any

# Official MOE 108 General Guidelines (Table 4) — Elementary School Statutory Weekly Periods
DOMAIN_ORDER = [
    "國語文",
    "本土語文",
    "英語文",
    "數學",
    "生活課程",
    "社會",
    "自然科學",
    "藝術",
    "綜合活動",
    "健康與體育",
]

DOMAIN_ALIASES = {
    "國語": "國語文",
    "國語文": "國語文",
    "本土語": "本土語文",
    "本土語文": "本土語文",
    "本土語文/臺灣手語/新住民語文": "本土語文",
    "本土語文/新住民語文": "本土語文",
    "閩南語": "本土語文",
    "客語": "本土語文",
    "原住民族語": "本土語文",
    "英語": "英語文",
    "英文": "英語文",
    "英語文": "英語文",
    "數學": "數學",
    "生活": "生活課程",
    "生活課程": "生活課程",
    "社會": "社會",
    "自然": "自然科學",
    "自然科學": "自然科學",
    "藝術": "藝術",
    "藝文": "藝術",
    "綜合": "綜合活動",
    "綜合活動": "綜合活動",
    "健體": "健康與體育",
    "健康與體育": "健康與體育",
}

STATUTORY_RULES: dict[int, dict[str, Any]] = {
    1: {
        "stage": "第一學習階段",
        "domains": {"國語文": 6, "本土語文": 1, "英語文": 0, "數學": 4, "生活課程": 6, "社會": 0, "自然科學": 0, "藝術": 0, "綜合活動": 0, "健康與體育": 3},
        "domain_total": 20,
        "elastic_min": 2,
        "elastic_max": 4,
        "total_min": 22,
        "total_max": 24,
    },
    2: {
        "stage": "第一學習階段",
        "domains": {"國語文": 6, "本土語文": 1, "英語文": 0, "數學": 4, "生活課程": 6, "社會": 0, "自然科學": 0, "藝術": 0, "綜合活動": 0, "健康與體育": 3},
        "domain_total": 20,
        "elastic_min": 2,
        "elastic_max": 4,
        "total_min": 22,
        "total_max": 24,
    },
    3: {
        "stage": "第二學習階段",
        "domains": {"國語文": 5, "本土語文": 1, "英語文": 1, "數學": 4, "生活課程": 0, "社會": 3, "自然科學": 3, "藝術": 3, "綜合活動": 2, "健康與體育": 3},
        "domain_total": 25,
        "elastic_min": 3,
        "elastic_max": 6,
        "total_min": 28,
        "total_max": 31,
    },
    4: {
        "stage": "第二學習階段",
        "domains": {"國語文": 5, "本土語文": 1, "英語文": 1, "數學": 4, "生活課程": 0, "社會": 3, "自然科學": 3, "藝術": 3, "綜合活動": 2, "健康與體育": 3},
        "domain_total": 25,
        "elastic_min": 3,
        "elastic_max": 6,
        "total_min": 28,
        "total_max": 31,
    },
    5: {
        "stage": "第三學習階段",
        "domains": {"國語文": 5, "本土語文": 1, "英語文": 2, "數學": 4, "生活課程": 0, "社會": 3, "自然科學": 3, "藝術": 3, "綜合活動": 2, "健康與體育": 3},
        "domain_total": 26,
        "elastic_min": 4,
        "elastic_max": 7,
        "total_min": 30,
        "total_max": 33,
    },
    6: {
        "stage": "第三學習階段",
        "domains": {"國語文": 5, "本土語文": 1, "英語文": 2, "數學": 4, "生活課程": 0, "社會": 3, "自然科學": 3, "藝術": 3, "綜合活動": 2, "健康與體育": 3},
        "domain_total": 26,
        "elastic_min": 4,
        "elastic_max": 7,
        "total_min": 30,
        "total_max": 33,
    },
}


def plan_root(vault: Path, year: str) -> Path:
    return vault / "01專案" / f"{year}_學校課程計畫"


def sanitize_filename(name: str) -> str:
    return re.sub(r'[\\/:*?"<>|]', "_", name).strip()


def fmt_num(val: float | int) -> str:
    f = round(float(val), 2)
    return str(int(f)) if abs(f - int(f)) < 1e-6 else f"{f:g}"


def split_multi(value: str) -> list[str]:
    if not value:
        return []
    return [x.strip() for x in re.split(r"[|、,，;；]", value) if x.strip()]


def yaml_list(items: list[str], wikilink: bool = False) -> str:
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


def normalize_domain(raw: str) -> str:
    cleaned = raw.strip()
    return DOMAIN_ALIASES.get(cleaned, cleaned)


def classify_elastic_kind(category: str) -> str:
    """Normalize school's elastic category string into one of the 4 official MOE categories."""
    c = category.strip()
    if any(k in c for k in ("統整", "主題", "專題", "議題探究")):
        return "inquiry"
    if any(k in c for k in ("社團", "技藝")):
        return "club"
    if any(k in c for k in ("特殊需求", "特需", "資源班", "資優")):
        return "special_need"
    return "other"


# ---------------------------------------------------------------------------
# Subcommand 0: scan-folder (School-Agnostic Curriculum Folder Discovery)
# ---------------------------------------------------------------------------

def classify_curriculum_doc(filename: str, head_text: str) -> str:
    combo = f"{filename}\n{head_text[:600]}"
    if any(k in combo for k in ("學習節數分配表", "領域學習課程(A)", "彈性學習課程 (B)")):
        return "period_table_doc"
    if any(k in combo for k in ("彈性課程分配表", "彈性學習節數分配表")):
        return "elastic_allocation_doc"
    if any(k in combo for k in ("彈性課程教案", "彈性課程方案", "彈性學習課程規畫表", "校訂課程")):
        return "elastic_plans_doc"
    if any(k in combo for k in ("各領域教學進度表", "教學計劃一覽", "教學進度表")):
        return "domain_schedule_doc"
    if any(k in combo for k in ("學校願景", "SWOT", "課程規劃架構", "背景分析")):
        return "vision_and_framework_doc"
    if any(k in combo for k in ("法定重要教育工作", "公開授課", "課程評鑑", "評量計畫", "母語日", "家庭教育")):
        return "statutory_and_subplan_doc"
    return "other_doc"


def parse_period_table_markdown(text: str) -> list[dict[str, Any]]:
    """Parse Grade 1-6 weekly periods from typical Taiwan school period-allocation Markdown tables.

    Handles both low-grade rows (10-12 numbers: 國 本 英 數 生 技 健 小計 統 社 特 他 總) and
    mid/high-grade rows (14-16 numbers: 國 本 英 數 社 自 藝 綜 技 健 小計 統 社 特 他 總).
    Supports decimal periods like 0.5, 1.5, 2.5.
    """
    grade_chars = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6}
    lines = text.splitlines()
    extracted: list[dict[str, Any]] = []

    for i, line in enumerate(lines):
        s = line.strip()
        # Look for a grade anchor ("一", "二"... on previous line or same line followed by "年")
        g_num = None
        if s in grade_chars and i + 1 < len(lines) and "年" in lines[i + 1]:
            g_num = grade_chars[s]
            data_line = lines[i + 1]
        elif re.match(r"^[|]?\s*([一二三四五六])\s*年", s):
            m = re.match(r"^[|]?\s*([一二三四五六])\s*年", s)
            g_num = grade_chars[m.group(1)]  # type: ignore[union-attr]
            data_line = s
        else:
            continue

        # Strip date tokens like 4/21 or 115/06/27 before extracting period numbers
        cleaned = re.sub(r"\b\d{1,4}/\d{1,2}(?:/\d{1,2})?\b", " ", data_line)
        nums = [float(x) for x in re.findall(r"\b\d+(?:\.\d+)?\b", cleaned)]
        if len(nums) < 10:
            continue

        # Locate domain_total anchor (20 for G1-2, 25 for G3-4, 26 for G5-6)
        rule = STATUTORY_RULES[g_num]
        target_dom_total = rule["domain_total"]
        anchor_idx = None
        for idx, val in enumerate(nums):
            if abs(val - target_dom_total) < 1e-6 and idx >= 5 and len(nums) - idx >= 5:
                anchor_idx = idx
                break
        if anchor_idx is None:
            continue

        dom_nums = nums[:anchor_idx]
        tail_nums = nums[anchor_idx + 1 :]  # [統整性, 社團, 特需, 其他類, 總節數]
        if len(tail_nums) < 5:
            continue

        e_inquiry, e_club, e_special, e_other, weekly_total = tail_nums[:5]
        elastic_sum = round(e_inquiry + e_club + e_special + e_other, 2)

        domains: dict[str, float] = {}
        if g_num <= 2 and len(dom_nums) == 7:
            # 國語 本土 英語 數學 生活 科技(0) 健體
            domains = {
                "國語文": dom_nums[0], "本土語文": dom_nums[1], "英語文": dom_nums[2],
                "數學": dom_nums[3], "生活課程": dom_nums[4], "社會": 0, "自然科學": 0,
                "藝術": 0, "綜合活動": 0, "健康與體育": dom_nums[6],
            }
        elif g_num >= 3 and len(dom_nums) == 10:
            # 國語 本土 英語 數學 社會 自然 藝術 綜合 科技(0) 健體
            domains = {
                "國語文": dom_nums[0], "本土語文": dom_nums[1], "英語文": dom_nums[2],
                "數學": dom_nums[3], "生活課程": 0, "社會": dom_nums[4], "自然科學": dom_nums[5],
                "藝術": dom_nums[6], "綜合活動": dom_nums[7], "健康與體育": dom_nums[9],
            }
        else:
            # Fallback to statutory template if column layout differs unusually
            domains = dict(rule["domains"])

        extracted.append({
            "grade": g_num,
            "domains": domains,
            "domain_total": target_dom_total,
            "elastic_breakdown": {
                "統整性主題/專題/議題探究": e_inquiry,
                "社團活動與技藝": e_club,
                "特殊需求領域": e_special,
                "其他類": e_other,
            },
            "elastic_total": elastic_sum,
            "weekly_total": weekly_total,
            "matches_table4": (
                abs(sum(domains.values()) - target_dom_total) < 1e-6
                and rule["elastic_min"] <= elastic_sum <= rule["elastic_max"]
                and abs(target_dom_total + elastic_sum - weekly_total) < 1e-6
            ),
        })

    return extracted


def cmd_scan_folder(args: argparse.Namespace) -> int:
    folder = Path(args.folder).expanduser().resolve()
    if not folder.exists() or not folder.is_dir():
        print(json.dumps({"error": f"Folder not found: {folder}"}, ensure_ascii=False))
        return 1

    all_mds = sorted(folder.rglob("*.md"))
    skipped_duplicates = []
    classified: dict[str, list[dict[str, Any]]] = {}
    detected_periods: list[dict[str, Any]] = []
    detected_year = ""

    for md in all_mds:
        # Ignore typical OS duplicate downloads like "xxx (1).md"
        if re.search(r"\(\d+\)\.md$", md.name):
            skipped_duplicates.append(str(md.relative_to(folder)))
            continue
        text = md.read_text(encoding="utf-8", errors="ignore")
        doc_role = classify_curriculum_doc(md.name, text)
        if not detected_year:
            m_yr = re.search(r"(11\d)\s*學年度|\b(11\d)(?:\.md|\(11\d|上傳)", md.name + "\n" + text[:400])
            if m_yr:
                detected_year = m_yr.group(1) or m_yr.group(2) or ""
        classified.setdefault(doc_role, []).append({
            "file": str(md.relative_to(folder)),
            "lines": text.count("\n") + 1,
            "size_kb": round(md.stat().st_size / 1024, 1),
        })
        if doc_role == "period_table_doc" and not detected_periods:
            detected_periods = parse_period_table_markdown(text)

    draft_csv_written = ""
    if args.out_csv and detected_periods:
        out_csv = Path(args.out_csv).expanduser().resolve()
        out_csv.parent.mkdir(parents=True, exist_ok=True)
        with out_csv.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([
                "row_type", "grade", "semester", "category", "course_axis",
                "course_name", "weekly_periods", "semester_periods", "publisher",
                "cross_domains", "integrated_issues", "description",
            ])
            for g_row in detected_periods:
                g = g_row["grade"]
                for dom in DOMAIN_ORDER:
                    p = g_row["domains"].get(dom, 0)
                    if p > 0:
                        writer.writerow(["domain", g, "全學年", dom, "", dom, fmt_num(p), fmt_num(p * 20), "（請填版本）", "", "", ""])
                for cat, ep in g_row["elastic_breakdown"].items():
                    if ep > 0:
                        writer.writerow([
                            "elastic", g, "全學年", cat, "（請填本校課程軸）",
                            f"{g}年級_{cat.split('/')[0]}（請補校訂課名）",
                            fmt_num(ep), fmt_num(ep * 20), "校本自編", "", "",
                            "自動從學校學習節數分配表草擬，請依貴校彈性課程分配表拆分或補齊課名",
                        ])
        draft_csv_written = str(out_csv)

    print(
        json.dumps(
            {
                "action": "scan-folder",
                "folder": str(folder),
                "detected_year": detected_year or None,
                "total_md_files": len(all_mds) - len(skipped_duplicates),
                "skipped_duplicate_files": skipped_duplicates,
                "classified_documents": classified,
                "detected_period_table": detected_periods,
                "draft_csv_written": draft_csv_written or None,
                "next_step_hint": "檢視 detected_period_table 與 elastic_allocation_doc／elastic_plans_doc，確認貴校專屬校本課程軸與校訂課程清單後，再執行 import 正式建檔。",
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


# ---------------------------------------------------------------------------
# Renderers
# ---------------------------------------------------------------------------

def render_period_table_md(config: dict[str, Any]) -> str:
    year = config["school_year"]
    sem1_w = config.get("sem1_weeks", 20)
    sem2_w = config.get("sem2_weeks", 20)
    lines = [
        "---",
        "categories:",
        '  - "[[Campus]]"',
        '  - "[[CurriculumPlan]]"',
        "type:",
        '  - "[[節數分配表]]"',
        f"created: {config.get('created', dt.date.today().isoformat())}",
        f"updated: {dt.date.today().isoformat()}",
        f'school_year: "{year}"',
        f'school: "{config.get("school", "")}"',
        'description: "依據 108 總綱表 4 規劃之國小 1–6 年級領域與彈性學習每週節數表（支援 0.5 節小數與學期總節數）"',
        "tags:",
        "  - campus/curriculum-plan",
        "---",
        "",
        f"# {year} 學年度各年級領域與彈性學習節數分配表",
        "",
        f"- **學校名稱**：{config.get('school') or '（未填寫）'}",
        f"- **學校願景**：{'、'.join(config.get('school_vision', [])) or '（未填寫）'}",
        f"- **學期週數**：上學期 {sem1_w} 週／下學期 {sem2_w} 週（每節 40 分鐘）",
        "",
    ]

    for sem in ("上", "下"):
        weeks = sem1_w if sem == "上" else sem2_w
        lines.append(f"## 第{'一' if sem == '上' else '二'}學期（{year}-{'1' if sem == '上' else '2'}，{weeks} 週）每週節數總表")
        lines.append("")
        header = "| 年級 | " + " | ".join(DOMAIN_ORDER) + " | 部定小計 | 校訂彈性(週) | 校訂彈性(學期) | 每週總節數 |"
        sep = "| :---: | " + " | ".join([":---:"] * len(DOMAIN_ORDER)) + " | :---: | :---: | :---: | :---: |"
        lines.append(header)
        lines.append(sep)
        for g in range(1, 7):
            g_data = config["grades"].get(str(g), {}).get(sem, {})
            doms = g_data.get("domains", {})
            elastics = g_data.get("elastic_courses", [])
            dom_vals = [float(doms.get(d, {}).get("weekly_periods", 0)) for d in DOMAIN_ORDER]
            dom_sum = round(sum(dom_vals), 2)
            el_sum = round(sum(float(c.get("weekly_periods", 0)) for c in elastics), 2)
            el_sem_sum = round(sum(float(c.get("semester_periods", float(c.get("weekly_periods", 0)) * weeks)) for c in elastics), 2)
            tot = round(dom_sum + el_sum, 2)
            row = (
                f"| {g} 年級 | "
                + " | ".join(fmt_num(v) for v in dom_vals)
                + f" | **{fmt_num(dom_sum)}** | **{fmt_num(el_sum)}** | **{fmt_num(el_sem_sum)}節** | **{fmt_num(tot)}** |"
            )
            lines.append(row)
        lines.append("")

        lines.append(f"### 第{'一' if sem == '上' else '二'}學期部定領域教科書版本一覽")
        lines.append("")
        lines.append("| 年級 | " + " | ".join(DOMAIN_ORDER) + " |")
        lines.append("| :---: | " + " | ".join([":---:"] * len(DOMAIN_ORDER)) + " |")
        for g in range(1, 7):
            doms = config["grades"].get(str(g), {}).get(sem, {}).get("domains", {})
            pubs = [doms.get(d, {}).get("publisher", "—") or "—" for d in DOMAIN_ORDER]
            lines.append(f"| {g} 年級 | " + " | ".join(pubs) + " |")
        lines.append("")

    return "\n".join(lines)


def render_overview_md(config: dict[str, Any]) -> str:
    year = config["school_year"]
    today = dt.date.today().isoformat()
    vision_yaml = yaml_list(config.get("school_vision", []), wikilink=False)
    vision_str = "、".join(config.get("school_vision", [])) or "（尚未填寫）"
    axes_str = "、".join(config.get("course_axes", [])) or "（依本校校訂課程自訂）"
    esc = lambda s: s.replace('"', '\\"')
    return f"""---
categories:
  - "[[Campus]]"
  - "[[CurriculumPlan]]"
type:
  - "[[學校總體課程計畫]]"
created: {config.get('created', today)}
updated: {today}
school_year: "{esc(year)}"
school: "{esc(config.get('school', ''))}"
school_vision: {vision_yaml}
sem1_weeks: {config.get('sem1_weeks', 20)}
sem2_weeks: {config.get('sem2_weeks', 20)}
compliance_status: pending
status: "🌱"
description: "{esc(year)} 學年度國小學校總體課程計畫總覽"
tags:
  - campus/curriculum-plan
---

# {year} 學年度學校總體課程計畫總覽

## 一、學校基本資訊與願景
- **學校名稱**：{config.get('school') or '（請補充）'}
- **學年度**：{year} 學年度（上學期 {config.get('sem1_weeks', 20)} 週／下學期 {config.get('sem2_weeks', 20)} 週）
- **學校願景**：{vision_str}
- **本校校訂課程主軸**：{axes_str}
- **法定節數分配表**：[[01_各年級領域與彈性節數分配表]]

## 二、全校校訂（彈性學習）課程清單
> 校訂課程檔案集中於本資料夾 `校訂課程/`，可執行 `curriculum_plan_tool.py validate --year {year}` 檢核法定節數與缺漏欄位。

![[Lessons_Iteration.base]]

## 三、送審與發佈週知檢核
- [ ] 執行 `validate` 確認 1–6 年級領域與彈性節數 100% 符合 108 總綱表 4
- [ ] 依各彈性類別補齊校訂課程之 108 課綱指標、表現任務或法定宣導時數
- [ ] 經課程發展委員會審議通過
- [ ] 執行 `export` 產出送審彙整包（Markdown＋CSV）與公開週知公告頁（HTML）
"""


def render_school_based_course_md(
    course: dict[str, Any],
    year: str,
    school: str,
    school_vision: list[str],
    weeks: int,
) -> str:
    today = dt.date.today().isoformat()
    grade = course["grade"]
    sem = course["semester"]
    sem_code = "1" if sem == "上" else "2"
    title = course["course_name"]
    weekly_p = float(course["weekly_periods"])
    sem_p = float(course.get("semester_periods") or round(weekly_p * weeks, 2))
    total_mins = int(round(sem_p * 40))
    axis = course.get("course_axis", "")
    esc = lambda s: str(s).replace('"', '\\"')

    cross_domains = course.get("cross_domains", [])
    issues = course.get("integrated_issues", [])
    desc = course.get("description", "")

    return f"""---
categories:
  - "[[Campus]]"
  - "[[Lessons]]"
type:
  - "[[校訂課程]]"
created: {today}
updated: {today}
school_year: "{esc(year)}-{sem_code}"
subject: "[[彈性學習課程]]"
elastic_category: "{esc(course.get('category', '統整性主題/專題/議題探究'))}"
course_axis: "{esc(axis)}"
grade: {grade}
semester: "{esc(sem)}"
publisher: "{esc(course.get('publisher', '校本自編'))}"
unit: "{esc(title)}"
weeks: {weeks}
weekly_periods: {fmt_num(weekly_p)}
semester_periods: {fmt_num(sem_p)}
periods: {fmt_num(sem_p)}
duration_minutes: {total_mins}
author: ""
school: "{esc(school)}"
school_vision: {yaml_list(school_vision, wikilink=False)}
cross_domains: {yaml_list(cross_domains, wikilink=True)}
core_competencies: []
learning_performance: []
learning_content: []
integrated_issues: {yaml_list(issues, wikilink=True)}
assessment_methods: []
status: "🌱"
needs_revision: true
last_taught: ""
topics: []
related: []
description: "{esc(desc)}"
tags:
  - campus/lesson
  - campus/school-based
---

# 【校訂課程／彈性學習】{grade}年級{sem}學期－{title}

## 一、基本資料

- **課程名稱**：{title}
- **彈性學習類別**：{course.get('category', '統整性主題/專題/議題探究')}
- **本校課程軸**：{axis or '（依本校校訂課程架構填寫）'}
- **實施年級與學期**：國小 {grade} 年級（第{'一' if sem == '上' else '二'}學期）
- **實施週數與節數**：共 {weeks} 週，平均每週 {fmt_num(weekly_p)} 節，學期共 {fmt_num(sem_p)} 節（{total_mins} 分鐘）
- **設計者／社群**：（待補）
- **扣合之學校願景**：{'、'.join(school_vision) or '（待補）'}

---

## 二、課程設計理念與校本脈絡

1. **設計理念與校本特色**：{desc or '（待補：說明如何呼應學校願景與在地特色）'}
2. **學生需求與先備分析**：（待補）

---

## 三、核心素養、跨領域學習重點與議題融入（108課綱）

| 項目 | 具體內容（請以 `lookup_curriculum.py --subjects` 查證 108 課綱原文補齊） |
| :--- | :--- |
| **總綱核心素養** | （待補） |
| **跨領域核心素養呼應** | （待補） |
| **跨領域學習表現** | （待補） |
| **跨領域學習內容** | （待補） |
| **議題融入實質內涵** | {'、'.join(issues) if issues else '（待補）'} |

---

## 四、課程目標與 UbD 核心架構

- **核心大概念（Big Idea）**：
- **探究核心問題（Essential Questions）**：
  1. 
  2. 
- **課程學習目標**：
  1. **認知**：
  2. **技能**：
  3. **情意與實踐**：

---

## 五、學期課程進度總表（跨週次規劃）

| 週次 | 單元／主題名稱 | 教學重點與探究活動 | 學習資源／場域 | 評量與階段產出 | 對應單節教案連結 |
| :---: | :--- | :--- | :--- | :--- | :--- |
| 第 1–5 週 | （待補） | | | | |
| 第 6–12 週 | （待補） | | | | |
| 第 13–{weeks} 週 | （待補） | | | | |

---

## 六、真實情境表現任務（GRASPS）與評量規準

### 1. 核心表現任務設計
- **目標（Goal）**：
- **角色（Role）**：
- **對象／觀眾（Audience）**：
- **真實情境（Situation）**：
- **成品／展現（Product / Performance）**：
- **成功標準（Standards）**：

### 2. 評量規準（Rubrics）

| 評量向度 | 優良（3 分） | 達標（2 分） | 再加油（1 分） |
| :--- | :--- | :--- | :--- |
| **探究深度與內容** | | | |
| **跨領域工具／表達運用** | | | |
| **團隊合作與反思實踐** | | | |

---

## 七、教學資源、踏查安全與行政配合備忘
- **社區資源／外聘協力**：
- **校外踏查安全與保險提醒**：
- **所需設備或經費項目**：

---

## 八、歷年實施復盤與課發會滾動修正紀錄（只追加、不覆寫）
- **{today}（{year}-{sem_code}）**：
  - **匯入備忘**：自年度課程計畫表匯入建檔，待補齊 108 課綱指標與教學進度。
"""


# ---------------------------------------------------------------------------
# Subcommand 1: import
# ---------------------------------------------------------------------------

def cmd_import(args: argparse.Namespace) -> int:
    vault = Path(args.vault).expanduser().resolve()
    csv_path = Path(args.csv).expanduser().resolve()
    if not csv_path.exists():
        print(json.dumps({"error": f"CSV not found: {csv_path}"}, ensure_ascii=False))
        return 1

    year = str(args.year).strip()
    school = args.school.strip()
    vision = split_multi(args.vision)
    sem1_weeks = args.sem1_weeks
    sem2_weeks = args.sem2_weeks
    today = dt.date.today().isoformat()
    axes_seen: list[str] = []

    config: dict[str, Any] = {
        "school_year": year,
        "school": school,
        "school_vision": vision,
        "course_axes": [],
        "sem1_weeks": sem1_weeks,
        "sem2_weeks": sem2_weeks,
        "created": today,
        "updated": today,
        "grades": {str(g): {"上": {"domains": {}, "elastic_courses": []}, "下": {"domains": {}, "elastic_courses": []}} for g in range(1, 7)},
    }

    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rtype = (row.get("row_type") or "").strip().lower()
            grade_str = (row.get("grade") or "").strip()
            if grade_str not in ("1", "2", "3", "4", "5", "6"):
                continue
            sem_raw = (row.get("semester") or "全學年").strip()
            sems = ["上", "下"] if sem_raw in ("全學年", "全年", "上下", "both", "") else [sem_raw]
            wp_str = (row.get("weekly_periods") or "").strip()
            sp_str = (row.get("semester_periods") or "").strip()
            publisher = (row.get("publisher") or "").strip()
            cat = (row.get("category") or "").strip()
            axis = (row.get("course_axis") or "").strip()
            if axis and axis not in axes_seen and "（請填" not in axis:
                axes_seen.append(axis)
            cname = (row.get("course_name") or cat).strip()
            desc = (row.get("description") or "").strip()

            for sem in sems:
                if sem not in ("上", "下"):
                    continue
                weeks = sem1_weeks if sem == "上" else sem2_weeks
                if wp_str:
                    weekly_p = round(float(wp_str), 2)
                    sem_p = round(float(sp_str), 2) if sp_str else round(weekly_p * weeks, 2)
                elif sp_str:
                    sem_p = round(float(sp_str), 2)
                    weekly_p = round(sem_p / weeks, 2)
                else:
                    weekly_p, sem_p = 0.0, 0.0

                bucket = config["grades"][grade_str][sem]
                if rtype == "domain":
                    dom = normalize_domain(cat)
                    bucket["domains"][dom] = {
                        "weekly_periods": weekly_p,
                        "semester_periods": sem_p,
                        "publisher": publisher or "審定版",
                        "note": desc,
                    }
                elif rtype == "elastic":
                    bucket["elastic_courses"].append({
                        "grade": int(grade_str),
                        "semester": sem,
                        "category": cat or "統整性主題/專題/議題探究",
                        "course_axis": axis,
                        "course_name": cname,
                        "weekly_periods": weekly_p,
                        "semester_periods": sem_p,
                        "publisher": publisher or "校本自編",
                        "cross_domains": split_multi(row.get("cross_domains") or ""),
                        "integrated_issues": split_multi(row.get("integrated_issues") or ""),
                        "description": desc,
                    })

    config["course_axes"] = axes_seen
    root = plan_root(vault, year)
    sb_dir = root / "校訂課程"

    created_courses = []
    skipped_courses = []

    if not args.dry_run:
        root.mkdir(parents=True, exist_ok=True)
        sb_dir.mkdir(parents=True, exist_ok=True)
        (root / "plan_config.json").write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
        (root / "00_學校總體課程計畫總覽.md").write_text(render_overview_md(config), encoding="utf-8")
        (root / "01_各年級領域與彈性節數分配表.md").write_text(render_period_table_md(config), encoding="utf-8")

    for g in range(1, 7):
        for sem in ("上", "下"):
            weeks = sem1_weeks if sem == "上" else sem2_weeks
            for course in config["grades"][str(g)][sem]["elastic_courses"]:
                fname = sanitize_filename(f"{g}{sem}_{course['course_name']}.md")
                fpath = sb_dir / fname
                rel = str(fpath.relative_to(vault))
                if fpath.exists():
                    skipped_courses.append(rel)
                    continue
                created_courses.append(rel)
                if not args.dry_run:
                    fpath.write_text(
                        render_school_based_course_md(course, year, school, vision, weeks),
                        encoding="utf-8",
                    )

    print(
        json.dumps(
            {
                "action": "import",
                "dry_run": args.dry_run,
                "plan_dir": str(root.relative_to(vault)),
                "school_year": year,
                "school": school,
                "course_axes": axes_seen,
                "created_school_based_count": len(created_courses),
                "skipped_existing_count": len(skipped_courses),
                "created_school_based": created_courses,
                "skipped_existing": skipped_courses,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


# ---------------------------------------------------------------------------
# Subcommand 2: validate (MOE Table 4 + Category-Aware Elastic Gap Check)
# ---------------------------------------------------------------------------

def run_validation(vault: Path, year: str) -> dict[str, Any]:
    root = plan_root(vault, year)
    cfg_path = root / "plan_config.json"
    if not cfg_path.exists():
        return {"error": f"plan_config.json not found at {cfg_path}"}

    config = json.loads(cfg_path.read_text(encoding="utf-8"))
    period_errors: list[dict[str, Any]] = []
    period_summary: list[dict[str, Any]] = []

    for g in range(1, 7):
        rule = STATUTORY_RULES[g]
        for sem in ("上", "下"):
            weeks = config.get("sem1_weeks", 20) if sem == "上" else config.get("sem2_weeks", 20)
            g_data = config["grades"].get(str(g), {}).get(sem, {})
            doms = g_data.get("domains", {})
            elastics = g_data.get("elastic_courses", [])

            dom_sum = 0.0
            grade_errs = []
            for d in DOMAIN_ORDER:
                expected = float(rule["domains"][d])
                actual = round(float(doms.get(d, {}).get("weekly_periods", 0)), 2)
                dom_sum = round(dom_sum + actual, 2)
                if abs(actual - expected) > 1e-6:
                    grade_errs.append(f"{d} 應為 {fmt_num(expected)} 節，目前為 {fmt_num(actual)} 節")

            el_sum = round(sum(float(c.get("weekly_periods", 0)) for c in elastics), 2)
            el_sem_sum = round(sum(float(c.get("semester_periods", float(c.get("weekly_periods", 0)) * weeks)) for c in elastics), 2)
            tot = round(dom_sum + el_sum, 2)

            if abs(dom_sum - rule["domain_total"]) > 1e-6:
                grade_errs.append(f"部定領域總計應為 {rule['domain_total']} 節，目前為 {fmt_num(dom_sum)} 節")
            if not (rule["elastic_min"] - 1e-6 <= el_sum <= rule["elastic_max"] + 1e-6):
                grade_errs.append(
                    f"彈性學習每週節數應介於 {rule['elastic_min']}–{rule['elastic_max']} 節，目前為 {fmt_num(el_sum)} 節（學期 {fmt_num(el_sem_sum)} 節）"
                )
            if not (rule["total_min"] - 1e-6 <= tot <= rule["total_max"] + 1e-6):
                grade_errs.append(
                    f"每週總節數應介於 {rule['total_min']}–{rule['total_max']} 節，目前為 {fmt_num(tot)} 節"
                )

            item = {
                "grade": g,
                "semester": sem,
                "stage": rule["stage"],
                "domain_total": dom_sum,
                "elastic_total": el_sum,
                "elastic_semester_total": el_sem_sum,
                "weekly_total": tot,
                "passed": len(grade_errs) == 0,
                "errors": grade_errs,
            }
            period_summary.append(item)
            if grade_errs:
                period_errors.append(item)

    # Category-aware audit of school-based course files
    sb_dir = root / "校訂課程"
    school_based_gaps: list[dict[str, Any]] = []
    total_sb_files = 0
    if sb_dir.exists():
        for md in sorted(sb_dir.glob("*.md")):
            if "Template" in md.name:
                continue
            total_sb_files += 1
            text = md.read_text(encoding="utf-8")
            fm = parse_simple_frontmatter(text)
            cat_str = str(fm.get("elastic_category", ""))
            kind = classify_elastic_kind(cat_str)

            gaps = []
            # Common required fields across all 4 MOE elastic categories
            if not fm.get("school_vision"):
                gaps.append("學校願景 (school_vision)")
            if "（待補）" in text:
                gaps.append("內文含未填寫的「（待補）」欄位")

            if kind == "inquiry":
                for key, label in [
                    ("cross_domains", "跨領域 (cross_domains)"),
                    ("core_competencies", "核心素養編碼 (core_competencies)"),
                    ("learning_performance", "學習表現編碼 (learning_performance)"),
                    ("integrated_issues", "融入議題 (integrated_issues)"),
                ]:
                    if not fm.get(key):
                        gaps.append(label)
                if re.search(r"\*\*核心大概念（Big Idea）\*\*：\s*$", text, flags=re.MULTILINE):
                    gaps.append("核心大概念 (Big Idea)")
                if re.search(r"\*\*目標（Goal）\*\*：\s*$", text, flags=re.MULTILINE):
                    gaps.append("GRASPS 表現任務目標")
            elif kind == "club":
                if not fm.get("core_competencies"):
                    gaps.append("核心素養編碼 (core_competencies)")
            elif kind == "other":
                # Statutory advocacy / school-wide activities require integrated_issues or clear topic breakdown
                if not fm.get("integrated_issues"):
                    gaps.append("對應法定議題／活動主題 (integrated_issues)")
            elif kind == "special_need":
                if not fm.get("core_competencies"):
                    gaps.append("核心素養或特需領域編碼 (core_competencies)")

            if gaps:
                raw_domains = fm.get("cross_domains", [])
                dom_names = [re.sub(r"[\[\]]", "", str(d)) for d in raw_domains] if isinstance(raw_domains, list) else []
                raw_issues = fm.get("integrated_issues", [])
                iss_names = [re.sub(r"[\[\]]", "", str(i)) for i in raw_issues] if isinstance(raw_issues, list) else []
                grade_val = fm.get("grade", "")
                unit_val = fm.get("unit", md.stem)
                suggested_cmd = (
                    f'python3 skills/campus-lesson-prep/scripts/lookup_curriculum.py '
                    f'--subjects "{",".join(dom_names) or "社會,國語"}" --grade {grade_val or 5} '
                    f'--query "{unit_val}" --issues "{",".join(iss_names)}"'
                )
                school_based_gaps.append({
                    "file": str(md.relative_to(vault)),
                    "grade": grade_val,
                    "elastic_category": cat_str,
                    "validation_profile": kind,
                    "unit": unit_val,
                    "missing": gaps,
                    "suggested_lookup_cmd": suggested_cmd,
                })

    all_passed = (len(period_errors) == 0) and (len(school_based_gaps) == 0)
    return {
        "action": "validate",
        "school_year": year,
        "all_passed": all_passed,
        "period_compliant": len(period_errors) == 0,
        "period_error_count": len(period_errors),
        "school_based_total": total_sb_files,
        "school_based_gap_count": len(school_based_gaps),
        "period_errors": period_errors,
        "school_based_gaps": school_based_gaps,
        "period_summary": period_summary,
    }


def cmd_validate(args: argparse.Namespace) -> int:
    vault = Path(args.vault).expanduser().resolve()
    report = run_validation(vault, str(args.year).strip())
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if "error" not in report else 1


# ---------------------------------------------------------------------------
# Subcommand 3: rollover
# ---------------------------------------------------------------------------

def cmd_rollover(args: argparse.Namespace) -> int:
    vault = Path(args.vault).expanduser().resolve()
    from_year = str(args.from_year).strip()
    to_year = str(args.to_year).strip()
    src_root = plan_root(vault, from_year)
    dst_root = plan_root(vault, to_year)

    if not src_root.exists() or not (src_root / "plan_config.json").exists():
        print(json.dumps({"error": f"Source plan not found: {src_root}"}, ensure_ascii=False))
        return 1
    if dst_root.exists() and not args.force:
        print(json.dumps({"error": f"Target year already exists: {dst_root} (use --force to overwrite)"}, ensure_ascii=False))
        return 1

    today = dt.date.today().isoformat()
    src_cfg = json.loads((src_root / "plan_config.json").read_text(encoding="utf-8"))
    new_cfg = json.loads(json.dumps(src_cfg))
    new_cfg["school_year"] = to_year
    new_cfg["created"] = today
    new_cfg["updated"] = today
    if args.sem1_weeks:
        new_cfg["sem1_weeks"] = args.sem1_weeks
    if args.sem2_weeks:
        new_cfg["sem2_weeks"] = args.sem2_weeks

    sb_src = src_root / "校訂課程"
    sb_files = sorted(sb_src.glob("*.md")) if sb_src.exists() else []
    rolled_files = []

    if not args.dry_run:
        dst_root.mkdir(parents=True, exist_ok=True)
        (dst_root / "校訂課程").mkdir(parents=True, exist_ok=True)
        (dst_root / "plan_config.json").write_text(json.dumps(new_cfg, ensure_ascii=False, indent=2), encoding="utf-8")
        (dst_root / "00_學校總體課程計畫總覽.md").write_text(render_overview_md(new_cfg), encoding="utf-8")
        (dst_root / "01_各年級領域與彈性節數分配表.md").write_text(render_period_table_md(new_cfg), encoding="utf-8")

    for md in sb_files:
        text = md.read_text(encoding="utf-8")
        updated_text = re.sub(
            rf'school_year:\s*"{re.escape(from_year)}(-[12])?"',
            rf'school_year: "{to_year}\1"',
            text,
        )
        updated_text = re.sub(r"updated:\s*\d{4}-\d{2}-\d{2}", f"updated: {today}", updated_text, count=1)
        updated_text = re.sub(r"needs_revision:\s*(?:true|false)", "needs_revision: true", updated_text, count=1)
        note_line = (
            f"\n- **{today}（{to_year} 學年度滾動升版）**：\n"
            f"  - 自 {from_year} 學年度課程計畫升版建立，請檢視上方歷年復盤紀錄並確認下學年度微調項目。\n"
        )
        updated_text = updated_text.rstrip() + "\n" + note_line
        dst_md = dst_root / "校訂課程" / md.name
        rolled_files.append(str(dst_md.relative_to(vault)))
        if not args.dry_run:
            dst_md.write_text(updated_text, encoding="utf-8")

    print(
        json.dumps(
            {
                "action": "rollover",
                "dry_run": args.dry_run,
                "from_year": from_year,
                "to_year": to_year,
                "target_dir": str(dst_root.relative_to(vault)),
                "rolled_school_based_count": len(rolled_files),
                "rolled_school_based_files": rolled_files,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


# ---------------------------------------------------------------------------
# Subcommand 4: export
# ---------------------------------------------------------------------------

def strip_internal_sections(md_text: str) -> str:
    body = md_text
    if body.startswith("---"):
        parts = body.split("---", 2)
        if len(parts) == 3:
            body = parts[2].strip()
    m = re.search(r"^##\s*[七八]、", body, flags=re.MULTILINE)
    if m:
        body = body[: m.start()].strip()
    return body


def cmd_export(args: argparse.Namespace) -> int:
    vault = Path(args.vault).expanduser().resolve()
    year = str(args.year).strip()
    root = plan_root(vault, year)
    cfg_path = root / "plan_config.json"
    if not cfg_path.exists():
        print(json.dumps({"error": f"plan_config.json not found at {cfg_path}"}, ensure_ascii=False))
        return 1

    config = json.loads(cfg_path.read_text(encoding="utf-8"))
    val_report = run_validation(vault, year)
    exp_dir = root / "exports"
    exp_dir.mkdir(parents=True, exist_ok=True)

    school = config.get("school") or "國民小學"
    vision = "、".join(config.get("school_vision", [])) or "（未填寫）"
    today = dt.date.today().isoformat()

    # 1. Excel-ready CSV (UTF-8 BOM)
    csv_out = exp_dir / f"{year}學年度_各年級節數總表.csv"
    with csv_out.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            "學年度", "學期", "年級", "學習階段", *DOMAIN_ORDER,
            "部定小計", "校訂彈性(週)", "校訂彈性(學期)", "每週總節數", "108總綱合規",
        ])
        for item in val_report["period_summary"]:
            g = str(item["grade"])
            sem = item["semester"]
            doms = config["grades"][g][sem]["domains"]
            vals = [fmt_num(doms.get(d, {}).get("weekly_periods", 0)) for d in DOMAIN_ORDER]
            writer.writerow([
                year,
                f"第{'一' if sem == '上' else '二'}學期",
                f"{g}年級",
                item["stage"],
                *vals,
                fmt_num(item["domain_total"]),
                fmt_num(item["elastic_total"]),
                fmt_num(item["elastic_semester_total"]),
                fmt_num(item["weekly_total"]),
                "符合" if item["passed"] else "待修正",
            ])

    # 2. Submission Markdown Bundle
    sb_dir = root / "校訂課程"
    sb_files = sorted(sb_dir.glob("*.md")) if sb_dir.exists() else []
    sub_md_parts = [
        f"# {school} {year} 學年度學校總體課程計畫（送審彙整版）",
        "",
        f"- **匯出日期**：{today}",
        f"- **學校願景**：{vision}",
        f"- **學期週數**：上學期 {config.get('sem1_weeks', 20)} 週／下學期 {config.get('sem2_weeks', 20)} 週",
        f"- **108 總綱節數檢核**：{'✅ 全數通過（1–6 年級上下學期均符合表 4 規定）' if val_report['period_compliant'] else '⚠️ 尚有 ' + str(val_report['period_error_count']) + ' 項節數待修正'}",
        f"- **校訂課程完整性**：共 {val_report['school_based_total']} 門（{'✅ 欄位齊備' if val_report['school_based_gap_count'] == 0 else '⚠️ 尚有 ' + str(val_report['school_based_gap_count']) + ' 門待補件'}）",
        "",
        "---",
        "",
        render_period_table_md(config).split("---", 2)[-1].strip(),
        "",
        "---",
        "",
        "# 全校校訂（彈性學習）課程計畫彙編",
        "",
    ]
    for md in sb_files:
        raw = md.read_text(encoding="utf-8")
        body = raw.split("---", 2)[-1].strip() if raw.startswith("---") else raw.strip()
        sub_md_parts.append(body)
        sub_md_parts.append("\n---\n")

    sub_md_out = exp_dir / f"{year}學年度_學校總體課程計畫_送審彙整.md"
    sub_md_out.write_text("\n".join(sub_md_parts), encoding="utf-8")

    # 3. Public Notice Standalone HTML
    h = html.escape
    period_rows_html = []
    for item in val_report["period_summary"]:
        if item["semester"] != "上":
            continue
        g = str(item["grade"])
        doms = config["grades"][g]["上"]["domains"]
        cells = "".join(f"<td>{fmt_num(doms.get(d, {}).get('weekly_periods', 0))}</td>" for d in DOMAIN_ORDER)
        badge = '<span class="badge ok">符合 108 總綱</span>' if item["passed"] else '<span class="badge warn">待確認</span>'
        period_rows_html.append(
            f"<tr><td><strong>{g} 年級</strong></td>{cells}"
            f"<td><strong>{fmt_num(item['domain_total'])}</strong></td>"
            f"<td><strong>{fmt_num(item['elastic_total'])}</strong></td>"
            f"<td><strong>{fmt_num(item['weekly_total'])}</strong></td>"
            f"<td>{badge}</td></tr>"
        )

    course_cards_html = []
    for md in sb_files:
        raw = md.read_text(encoding="utf-8")
        fm = parse_simple_frontmatter(raw)
        public_desc = fm.get("description") or ""
        grade_v = fm.get("grade", "")
        sem_v = fm.get("semester", "")
        unit_v = fm.get("unit") or md.stem
        cat_v = fm.get("elastic_category") or "校訂課程"
        axis_v = fm.get("course_axis") or ""
        sem_p_v = fm.get("semester_periods") or fm.get("periods") or ""
        doms_v = fm.get("cross_domains", [])
        doms_str = "、".join(re.sub(r"[\[\]]", "", str(x)) for x in doms_v) if isinstance(doms_v, list) else ""
        iss_v = fm.get("integrated_issues", [])
        iss_str = "、".join(re.sub(r"[\[\]]", "", str(x)) for x in iss_v) if isinstance(iss_v, list) else ""
        pub_body = strip_internal_sections(raw)
        m_big = re.search(r"\*\*核心大概念（Big Idea）\*\*：(.+)", pub_body)
        big_idea = m_big.group(1).strip() if m_big else ""
        meta_parts = [f"{grade_v} 年級{sem_v}學期", str(cat_v)]
        if axis_v:
            meta_parts.append(str(axis_v))
        if sem_p_v:
            meta_parts.append(f"{sem_p_v} 節")
        course_cards_html.append(
            f"""<article class="card">
  <div class="card-meta">{h(' · '.join(meta_parts))}</div>
  <h3>{h(str(unit_v))}</h3>
  <p>{h(str(public_desc or big_idea or '結合學校願景與在地特色之彈性學習課程。'))}</p>
  <div class="tags">
    {f'<span class="tag">跨領域：{h(doms_str)}</span>' if doms_str else ''}
    {f'<span class="tag">議題：{h(iss_str)}</span>' if iss_str else ''}
  </div>
</article>"""
        )

    html_out = exp_dir / f"{year}學年度_課程計畫公告頁.html"
    html_content = f"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>{h(school)} {h(year)} 學年度課程計畫公告</title>
<style>
  :root {{ --bg:#f7f8fa; --card:#ffffff; --ink:#1f2937; --muted:#6b7280; --accent:#1d4ed8; --line:#e5e7eb; }}
  body {{ font-family:-apple-system,BlinkMacSystemFont,"Noto Sans TC","PingFang TC",sans-serif; margin:0; background:var(--bg); color:var(--ink); line-height:1.65; }}
  header {{ background:linear-gradient(135deg,#1e3a8a,#2563eb); color:#fff; padding:2.5rem 1.5rem; }}
  .wrap {{ max-width:1080px; margin:0 auto; padding:0 1.25rem; }}
  header h1 {{ margin:0 0 .5rem; font-size:1.85rem; }}
  header p {{ margin:.25rem 0; opacity:.92; }}
  section {{ background:var(--card); border:1px solid var(--line); border-radius:12px; padding:1.5rem; margin:1.5rem 0; }}
  h2 {{ margin-top:0; font-size:1.25rem; border-left:4px solid var(--accent); padding-left:.65rem; }}
  .table-wrap {{ overflow-x:auto; }}
  table {{ width:100%; border-collapse:collapse; font-size:.92rem; }}
  th,td {{ border:1px solid var(--line); padding:.55rem .5rem; text-align:center; white-space:nowrap; }}
  th {{ background:#f1f5f9; font-weight:600; }}
  .badge {{ display:inline-block; padding:.15rem .5rem; border-radius:999px; font-size:.8rem; font-weight:600; }}
  .badge.ok {{ background:#dcfce7; color:#166534; }}
  .badge.warn {{ background:#fef3c7; color:#92400e; }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(290px,1fr)); gap:1rem; }}
  .card {{ border:1px solid var(--line); border-radius:10px; padding:1rem 1.15rem; background:#fcfdff; }}
  .card-meta {{ font-size:.8rem; color:var(--accent); font-weight:600; margin-bottom:.3rem; }}
  .card h3 {{ margin:.2rem 0 .5rem; font-size:1.05rem; }}
  .card p {{ margin:0 0 .7rem; color:#374151; font-size:.92rem; }}
  .tags {{ display:flex; flex-wrap:wrap; gap:.4rem; }}
  .tag {{ background:#eff6ff; color:#1e40af; padding:.15rem .5rem; border-radius:6px; font-size:.8rem; }}
  footer {{ text-align:center; color:var(--muted); font-size:.85rem; padding:1.5rem 0 2.5rem; }}
  @media print {{ body {{ background:#fff; }} section {{ break-inside:avoid; border:none; }} }}
</style>
</head>
<body>
<header>
  <div class="wrap">
    <h1>{h(school)} {h(year)} 學年度總體課程計畫公告</h1>
    <p>學校願景：{h(vision)} ｜ 上學期 {config.get('sem1_weeks', 20)} 週、下學期 {config.get('sem2_weeks', 20)} 週（每節 40 分鐘）</p>
    <p>公告更新日期：{h(today)}</p>
  </div>
</header>
<main class="wrap">
  <section>
    <h2>一、1–6 年級每週領域與彈性學習節數總表（依 108 課綱總綱表 4 規劃）</h2>
    <div class="table-wrap">
      <table>
        <thead>
          <tr><th>年級</th>{''.join(f'<th>{h(d)}</th>' for d in DOMAIN_ORDER)}<th>部定小計</th><th>校訂彈性</th><th>每週總節數</th><th>法規檢核</th></tr>
        </thead>
        <tbody>
          {''.join(period_rows_html)}
        </tbody>
      </table>
    </div>
  </section>
  <section>
    <h2>二、本校特色校訂（彈性學習）課程一覽</h2>
    <div class="grid">
      {''.join(course_cards_html) or '<p>尚無已登錄之校訂課程。</p>'}
    </div>
  </section>
</main>
<footer>
  <div class="wrap">{h(school)} 課程發展委員會製作 ｜ 本頁由 Campus 課程計畫系統自動匯出（已排除內部檢討備忘）</div>
</footer>
</body>
</html>
"""
    html_out.write_text(html_content, encoding="utf-8")

    print(
        json.dumps(
            {
                "action": "export",
                "school_year": year,
                "period_compliant": val_report["period_compliant"],
                "school_based_gap_count": val_report["school_based_gap_count"],
                "exports": {
                    "submission_markdown": str(sub_md_out.relative_to(vault)),
                    "periods_csv": str(csv_out.relative_to(vault)),
                    "public_notice_html": str(html_out.relative_to(vault)),
                },
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Taiwan Elementary School Annual Curriculum Plan Manager")
    sub = parser.add_subparsers(dest="command", required=True)

    p_scan = sub.add_parser("scan-folder", help="Auto-discover any school's Markdown curriculum folder & parse periods")
    p_scan.add_argument("--folder", required=True, help="Path to school curriculum Markdown folder")
    p_scan.add_argument("--out-csv", default="", help="Optional path to write auto-drafted CSV for review before import")

    p_imp = sub.add_parser("import", help="Import curriculum plan CSV into Obsidian Vault")
    p_imp.add_argument("--vault", required=True)
    p_imp.add_argument("--csv", required=True)
    p_imp.add_argument("--year", required=True, help="Academic year (e.g. 115)")
    p_imp.add_argument("--school", default="", help="School name")
    p_imp.add_argument("--vision", default="", help="Comma-separated school vision keywords")
    p_imp.add_argument("--sem1-weeks", type=int, default=20)
    p_imp.add_argument("--sem2-weeks", type=int, default=20)
    p_imp.add_argument("--dry-run", action="store_true")

    p_val = sub.add_parser("validate", help="Validate Grade 1-6 MOE statutory periods & category-aware school-based gaps")
    p_val.add_argument("--vault", required=True)
    p_val.add_argument("--year", required=True)

    p_rol = sub.add_parser("rollover", help="Rollover curriculum plan to next academic year")
    p_rol.add_argument("--vault", required=True)
    p_rol.add_argument("--from-year", required=True)
    p_rol.add_argument("--to-year", required=True)
    p_rol.add_argument("--sem1-weeks", type=int, default=0)
    p_rol.add_argument("--sem2-weeks", type=int, default=0)
    p_rol.add_argument("--force", action="store_true")
    p_rol.add_argument("--dry-run", action="store_true")

    p_exp = sub.add_parser("export", help="Export submission bundle (MD+CSV) and public-notice HTML")
    p_exp.add_argument("--vault", required=True)
    p_exp.add_argument("--year", required=True)

    args = parser.parse_args()
    if args.command == "scan-folder":
        return cmd_scan_folder(args)
    if args.command == "import":
        return cmd_import(args)
    if args.command == "validate":
        return cmd_validate(args)
    if args.command == "rollover":
        return cmd_rollover(args)
    if args.command == "export":
        return cmd_export(args)
    return 1


if __name__ == "__main__":
    sys.exit(main())
