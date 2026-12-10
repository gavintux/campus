#!/usr/bin/env python3
"""Extract and clean Taiwan MOE 108 Elementary School Curriculum Guidelines into compact JSON indexes.

Reads raw Markdown files converted from official Ministry of Education PDFs (e.g.,
~/Documents/部定課程/markdown/) and produces clean, single-line, elementary-only (Grades 1-6,
Stages I/II/III, -E- core competencies, and 19 integrated issues) JSON reference files under
skills/campus-lesson-prep/references/curriculum/.

Pure Python 3 standard library implementation.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

# Official 108 Curriculum General Core Competencies (三面九項 — verbatim from 十二年國教課程綱要總綱)
GENERAL_CORE_COMPETENCIES = [
    {
        "code": "A1",
        "dimension": "自主行動",
        "title": "身心素質與自我精進",
        "description": "具備身心健全發展的素質，擁有合宜的人性觀與自我觀，同時透過選擇、分析與運用新知，有效規劃生涯發展，探尋生命意義，並不斷自我精進，追求至善。",
    },
    {
        "code": "A2",
        "dimension": "自主行動",
        "title": "系統思考與解決問題",
        "description": "具備問題理解、思辨分析、推理批判的系統思考與後設思考素養，並能行動與反思，以有效處理及解決生活、生命問題。",
    },
    {
        "code": "A3",
        "dimension": "自主行動",
        "title": "規劃執行與創新應變",
        "description": "具備規劃及執行計畫的能力，並試探與發展多元專業知能、充實生活經驗，發揮創新精神，以因應社會變遷、增進個人的彈性適應力。",
    },
    {
        "code": "B1",
        "dimension": "溝通互動",
        "title": "符號運用與溝通表達",
        "description": "具備理解及使用語言、文字、數理、肢體及藝術等各種符號進行表達、溝通及互動，並能了解與同理他人，應用在日常生活及工作上。",
    },
    {
        "code": "B2",
        "dimension": "溝通互動",
        "title": "科技資訊與媒體素養",
        "description": "具備善用科技、資訊與各類媒體之能力，培養相關倫理及媒體識讀的素養，俾能分析、思辨、批判人與科技、資訊及媒體之關係。",
    },
    {
        "code": "B3",
        "dimension": "溝通互動",
        "title": "藝術涵養與美感素養",
        "description": "具備藝術感知、創作與鑑賞能力，體會藝術文化之美，透過生活美學的省思，豐富美感體驗，培養對美善的人事物，進行賞析、建構與分享的態度與能力。",
    },
    {
        "code": "C1",
        "dimension": "社會參與",
        "title": "道德實踐與公民意識",
        "description": "具備道德實踐的素養，從個人小我到社會公民，循序漸進，養成社會責任感及公民意識，主動關注公共議題並積極參與社會活動，關懷自然生態與人類永續發展，而展現知善、樂善與行善的品德。",
    },
    {
        "code": "C2",
        "dimension": "社會參與",
        "title": "人際關係與團隊合作",
        "description": "具備友善的人際情懷及與他人建立良好的互動關係，並發展與人溝通協調、包容異己、社會參與及服務等團隊合作的素養。",
    },
    {
        "code": "C3",
        "dimension": "社會參與",
        "title": "多元文化與國際理解",
        "description": "具備自我文化認同的信念，並尊重與欣賞多元文化，積極關心全球議題及國際情勢，且能順應時代脈動與社會需要，發展國際理解、多元文化價值觀與世界和平的胸懷。",
    },
]

SUBJECT_SPECS = [
    {
        "key": "chinese",
        "domain": "語文領域",
        "subject": "國語文",
        "aliases": ["國語", "國語文", "語文", "chinese"],
        "grades": [1, 2, 3, 4, 5, 6],
        "core_prefix": "國-E-",
        "guideline": "十二年國民基本教育課程綱要國民中小學暨普通型高級中等學校(語文領域─國語文).md",
        "handbook": "語文領域-國語文課程手冊(定稿版).md",
        "perf_mode": "linear",
        "cont_mode": "linear",
        "perf_re": r"^(?:◎)?[1-6]-[ⅠⅡⅢ]-\d+$",
        "cont_re": r"^(?:◎)?[A-D][a-d]-[ⅠⅡⅢ]-\d+$",
    },
    {
        "key": "english",
        "domain": "語文領域",
        "subject": "英語文",
        "aliases": ["英語", "英文", "英語文", "english"],
        "grades": [3, 4, 5, 6],
        "core_prefix": "英-E-",
        "guideline": "(發布版)國民中小學暨普通型高級中等學校-語文領域-英語文課程綱要.md",
        "handbook": "語文領域-英語文課程手冊（定稿版）.md",
        "perf_mode": "linear",
        "cont_mode": "dual_table",
        "perf_re": r"^(?:◎|\*)?[1-9]-[ⅡⅢ]-\d+$",
        "cont_re": r"^(?:◎|\*)?[A-D][a-d]?-[ⅡⅢ]-\d+$",
    },
    {
        "key": "math",
        "domain": "數學領域",
        "subject": "數學",
        "aliases": ["數學", "數學領域", "math"],
        "grades": [1, 2, 3, 4, 5, 6],
        "core_prefix": "數-E-",
        "guideline": "十二年國民基本教育課程綱要國民中小學暨普通型高級中等學校-數學領域.md",
        "handbook": "數學領域課程手冊（114年1月更新版）.md",
        "perf_mode": "linear",
        "cont_mode": "linear",
        "perf_re": r"^[nsrgafd]-(?:III|II|I)-\d+$",
        "cont_re": r"^[NSGRFD]-[1-6]-\d+$",
    },
    {
        "key": "life",
        "domain": "生活課程",
        "subject": "生活",
        "aliases": ["生活", "生活課程", "life"],
        "grades": [1, 2],
        "core_prefix": "生活-E-",
        "guideline": "(發布版)生活課程課程綱要.md",
        "handbook": "生活課程課程手冊(定稿版).md",
        "perf_mode": "linear",
        "cont_mode": "linear",
        "perf_re": r"^[1-7]-(?:I|Ⅰ)-\d+$",
        "cont_re": r"^[A-F]-(?:I|Ⅰ)-\d+$",
    },
    {
        "key": "science",
        "domain": "自然科學領域",
        "subject": "自然科學",
        "aliases": ["自然", "自然科學", "自然與生活科技", "science"],
        "grades": [3, 4, 5, 6],
        "core_prefix": "自-E-",
        "guideline": "十二年國民基本教育課程綱要國民中小學暨普通型高級中等校-自然科學領域.md",
        "handbook": "自然科學領域課程手冊(定稿版).md",
        "perf_mode": "dual_table",
        "cont_mode": "dual_table",
        "perf_re": r"^(?:ti|tr|tc|tm|po|pe|pa|pc|ai|ah|an)-[ⅡⅢ]-\d+$",
        "cont_re": r"^IN[a-g]-[ⅡⅢ]-\d+$",
    },
    {
        "key": "social",
        "domain": "社會領域",
        "subject": "社會",
        "aliases": ["社會", "社會領域", "social"],
        "grades": [3, 4, 5, 6],
        "core_prefix": "社-E-",
        "guideline": "十二年國民基本教育課程綱要國民中小學暨普通型高級中等校-社會領域.md",
        "handbook": "社會領域課程手冊（定稿版）.md",
        "perf_mode": "dual_table",
        "cont_mode": "dual_table",
        "perf_re": r"^[1-3][a-d]-[ⅡⅢ]-\d+$",
        "cont_re": r"^[A-D][a-d]-[ⅡⅢ]-\d+$",
    },
    {
        "key": "arts",
        "domain": "藝術領域",
        "subject": "藝術",
        "aliases": ["藝術", "音樂", "美勞", "視覺藝術", "表演藝術", "藝術與人文", "arts"],
        "grades": [3, 4, 5, 6],
        "core_prefix": "藝-E-",
        "guideline": "十二年國民基本教育課程綱要國民中小學暨普通型高級中等校-藝術領域.md",
        "handbook": "藝術領域課程手冊(定稿版).md",
        "perf_mode": "dual_table",
        "cont_mode": "dual_table",
        "perf_re": r"^[1-3]-[ⅡⅢ]-\d+$",
        "cont_re": r"^[音視表][EAP]-[ⅡⅢ]-\d+$",
    },
    {
        "key": "health_pe",
        "domain": "健康與體育領域",
        "subject": "健康與體育",
        "aliases": ["健體", "健康與體育", "健康", "體育", "health", "pe"],
        "grades": [1, 2, 3, 4, 5, 6],
        "core_prefix": "健體-E-",
        "guideline": "十二年國民基本教育課程綱要國民中小學暨普通型高級中等學校-健康與體育領域.md",
        "handbook": "健康與體育領域課程手冊（111年更新-定稿版）.md",
        "perf_mode": "linear",
        "cont_mode": "linear",
        "perf_re": r"^[1-4][a-d]-[ⅠⅡⅢ]-\d+$",
        "cont_re": r"^[A-I][a-d]-[ⅠⅡⅢ]-\d+$",
    },
    {
        "key": "integrative",
        "domain": "綜合活動領域",
        "subject": "綜合活動",
        "aliases": ["綜合", "綜合活動", "integrative"],
        "grades": [1, 2, 3, 4, 5, 6],
        "core_prefix": "綜-E-",
        "guideline": "十二年國民基本教育課程綱要國民中小學暨普通型高級中等校-綜合活動領域.md",
        "handbook": "綜合活動領域課程手冊(定稿版).md",
        "perf_mode": "dual_table",
        "cont_mode": "dual_table",
        "perf_re": r"^[1-3][a-d]-(?:III|II|I|Ⅰ|Ⅱ|Ⅲ)-\d+$",
        "cont_re": r"^[A-D][a-d]-(?:III|II|I|Ⅰ|Ⅱ|Ⅲ)-\d+$",
    },
    {
        "key": "indigenous",
        "domain": "語文領域",
        "subject": "本土語文（原住民族語文）",
        "aliases": ["原住民族語", "原民語", "本土語", "本土語文", "indigenous"],
        "grades": [1, 2, 3, 4, 5, 6],
        "core_prefix": "原-E-",
        "guideline": "十二年國民基本教育課程綱要語文領域-本土語文(原住民族語文)-發布版.md",
        "handbook": "語文領域-本土語文(原住民族語文)課程手冊（111年7月再版）.md",
        "perf_mode": "linear",
        "cont_mode": "linear",
        "perf_re": r"^(?:◎)?[1-6]-[ⅠⅡⅢ]-\d+$",
        "cont_re": r"^(?:◎)?[A-D][a-d]-[ⅠⅡⅢ]-\d+$",
    },
    {
        "key": "tech_info_elem",
        "domain": "科技與資訊教育（國小參考）",
        "subject": "科技與資訊",
        "aliases": ["資訊", "資訊教育", "科技", "科技教育", "電腦", "tech", "info"],
        "grades": [3, 4, 5, 6],
        "core_prefix": "",
        "guideline": "1090611_國民小學科技教育及資訊教育課程發展參考說明.md",
        "handbook": "科技領域課程手冊(定稿版).md",
        "perf_mode": "dual_table",
        "cont_mode": "dual_table",
        "perf_re": r"^(?:科議|資議)[a-z]-[ⅡⅢ]-\d+$",
        "cont_re": r"^(?:科議|資議)[A-Z]-[ⅡⅢ]-\d+$",
    },
]

ISSUES_19_META = [
    ("性別平等教育", "性"),
    ("人權教育", "人"),
    ("環境教育", "環"),
    ("海洋教育", "海"),
    ("科技教育", "科"),
    ("能源教育", "能"),
    ("家庭教育", "家"),
    ("原住民族教育", "原"),
    ("品德教育", "品"),
    ("生命教育", "生"),
    ("法治教育", "法"),
    ("資訊教育", "資"),
    ("安全教育", "安"),
    ("防災教育", "防"),
    ("生涯規劃教育", "涯"),
    ("多元文化教育", "多"),
    ("閱讀素養教育", "閱"),
    ("戶外教育", "戶"),
    ("國際教育", "國"),
]


def clean_cjk_text(text: str) -> str:
    """Repair PDF extraction artifacts: Kangxi radicals, stray CJK spaces, trailing fragments."""
    replacements = {
        "力": "力", "量": "量", "度": "度", "行": "行", "論": "論", "連": "連",
        "類": "類", "精": "精", "神": "神", "索": "索", "拓": "拓", "利": "利",
        "理": "理", "歷": "歷", "讀": "讀", "識": "識", "說": "說", "例": "例",
        "領": "領", "來": "來", "切": "切", "了": "了", "年": "年", "見": "見",
        "句": "句", "狀": "狀", "異": "異", "益": "益", "降": "降", "樂": "樂",
        "冷": "冷", "亂": "亂", "串": "串", "祿": "錄", "福": "福", "暴": "暴",
        "輻": "輻", "易": "易", "洞": "洞", "練": "練", "聯": "聯", "倫": "倫",
        "律": "律", "聆": "聆", "參": "參", "糖": "糖", "綠": "綠", "車": "車",
        "滑": "滑", "露": "露", "粒": "粒", "陸": "陸", "旅": "旅", "離": "離",
        "朗": "朗", "浪": "浪", "惡": "惡", "更": "更",
    }
    for bad, good in replacements.items():
        text = text.replace(bad, good)
    cjk = r"[\u4e00-\u9fff，。、；：！？（）「」『』《》〈〉—…‧]"
    prev = None
    while prev != text:
        prev = text
        text = re.sub(rf"({cjk})\s+({cjk})", r"\1\2", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def is_separator_row(line: str) -> bool:
    s = line.strip()
    return s.startswith("|") and bool(re.match(r"^\|[\s\-:|]+\|$", s))


def split_md_row(line: str) -> list[str]:
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    return [c.strip() for c in s.split("|")]


def is_page_or_header_noise(line: str) -> bool:
    s = line.strip()
    if not s or re.match(r"^\d{1,3}$", s):
        return True
    noise_kws = [
        "十二年國教課程綱要國民中小學暨普通型高中",
        "核心素養具體內涵",
        "總綱核心素養",
        "國民小學教育",
        "國民中學教育",
        "高級中等學校",
        "議題實質內涵",
        "議題學習主題",
        "【概念篇】十九項議題",
    ]
    return any(kw in s for kw in noise_kws)


def infer_stage_and_grades(code: str) -> tuple[str, list[int]]:
    m_grade = re.match(r"^[NSGRFD]-([1-6])-\d+", code)
    if m_grade:
        g = int(m_grade.group(1))
        stage = "I" if g <= 2 else ("II" if g <= 4 else "III")
        return stage, [g]
    if "Ⅲ" in code or "-III-" in code:
        return "III", [5, 6]
    if "Ⅱ" in code or "-II-" in code:
        return "II", [3, 4]
    if "Ⅰ" in code or "-I-" in code:
        return "I", [1, 2]
    return "E", [1, 2, 3, 4, 5, 6]


def extract_core_competencies_e(lines: list[str], prefix: str) -> list[dict[str, str]]:
    """Extract elementary (-E-) core competencies anchored from the RIGHT edge of the table.

    In MOE core-competency tables, right-hand columns are consistently [E, J, S-U] (with optional
    spacer columns), whereas left-hand columns frequently merge/collapse across PDF rows. Anchoring
    from the right edge (`right_offset = len(cells) - found_col`) prevents left-column bleed.
    """
    if not prefix:
        return []
    start = next((i for i, l in enumerate(lines) if i > 30 and re.match(r"^\s*肆、核心素養\s*$", l)), -1)
    end = next((i for i, l in enumerate(lines) if i > max(start, 30) and re.match(r"^\s*伍、學習重點\s*$", l)), -1)
    if start == -1 or end == -1:
        return []

    code_re = re.compile(rf"({re.escape(prefix)}[ABC][123])")
    other_stage_re = re.compile(r"-[JU]-[ABC][123]|S-U-[ABC][123]")
    gen_code_re = re.compile(r"^[ABC][123]$")
    items: dict[str, list[str]] = {}
    current_code: str | None = None
    right_offset: int | None = None
    done_current = False

    for raw in lines[start:end]:
        s = raw.strip()
        if not s or is_separator_row(s) or is_page_or_header_noise(s):
            continue
        if not s.startswith("|"):
            m = code_re.search(s)
            if m:
                current_code = m.group(1)
                done_current = False
                items.setdefault(current_code, [])
                rest = s[m.end():].strip()
                if rest:
                    items[current_code].append(rest)
            continue

        cells = split_md_row(s)
        found_col = None
        found_code = None
        found_match = None
        for idx, cell in enumerate(cells):
            m = code_re.search(cell)
            if m:
                found_col = idx
                found_code = m.group(1)
                found_match = m
                break

        if found_code is not None and found_col is not None and found_match is not None:
            current_code = found_code
            right_offset = len(cells) - found_col
            done_current = False
            items.setdefault(current_code, [])
            rem = cells[found_col][found_match.end():].strip()
            if rem:
                items[current_code].append(rem)
                if rem.endswith("。"):
                    done_current = True
            continue

        # If a new J/S-U row starts without an E code, stop current E item
        if any(other_stage_re.search(c) for c in cells):
            current_code = None
            done_current = True
            continue

        if current_code and not done_current and right_offset is not None:
            target_idx = len(cells) - right_offset
            if 0 <= target_idx < len(cells):
                frag = cells[target_idx].strip()
                if not frag:
                    continue
                if re.match(r"^[\(（]?[EJU][\)）]?$", frag) or gen_code_re.match(frag):
                    continue
                if other_stage_re.search(frag):
                    continue
                # Guard against general-description column text leaking in when column count shrinks
                if any(g["description"][:8] in frag for g in GENERAL_CORE_COMPETENCIES):
                    continue
                items[current_code].append(frag)
                if frag.endswith("。"):
                    # In MOE core competencies, every elementary -E- entry ends cleanly with a full stop
                    done_current = True

    result = []
    for code in sorted(items.keys(), key=lambda c: c[-2:]):
        text = clean_cjk_text("".join(items[code]))
        result.append({
            "code": code,
            "general_code": code[-2:],
            "text": text,
        })
    return result


def extract_section_focus_lines(lines: list[str], key: str) -> list[str]:
    if key == "tech_info_elem":
        start = next((i for i, l in enumerate(lines) if l.strip().startswith("肆、學習重點") and i > 20), 0)
        end = next((i for i, l in enumerate(lines) if l.strip().startswith("附錄一") and i > start), len(lines))
        return lines[start:end]
    start = next((i for i, l in enumerate(lines) if i > 35 and re.match(r"^\s*伍、學習重點\s*$", l)), 0)
    end = next((i for i, l in enumerate(lines) if i > start and re.match(r"^\s*陸、實施要點\s*$", l)), len(lines))
    chunk = lines[start:end]
    if key in ("science", "arts"):
        elem_start = next((i for i, l in enumerate(chunk) if "國民小學" in l and re.match(r"^[一（(]", l.strip())), 0)
        sec_start = next(
            (i for i, l in enumerate(chunk) if i > elem_start + 5 and re.match(r"^[二（(].*國民中學", l.strip())),
            len(chunk),
        )
        return chunk[elem_start:sec_start]
    if key == "integrative":
        # Skip Section 三、學習重點編碼說明 where examples like 「1a-II-1」中第一碼 appear
        tbl_start = next((i for i, l in enumerate(chunk) if "（一）國民小學" in l and i > 60), 0)
        return chunk[tbl_start:]
    return chunk


def extract_math_content_blocks(focus_lines: list[str]) -> dict[str, str]:
    """Parse Math elementary learning content blocks (N-1-1..D-6-2) cleanly from column 1 (+ overflow col 2)."""
    start = next((i for i, l in enumerate(focus_lines) if re.match(r"^\s*二、學習內容", l)), 0)
    # Stop at 7 年級 (Junior High)
    end = next((i for i, l in enumerate(focus_lines) if i > start and re.match(r"^\s*7\s*年級", l)), len(focus_lines))
    chunk = focus_lines[start:end]

    code_re = re.compile(r"^([NSGRFD]-[1-6]-\d+)$")
    # In Markdown tables converted from PDF, each entry starts 1 pipe-row BEFORE its `| --- |` separator!
    pipe_rows: list[tuple[bool, list[str]]] = []
    for raw in chunk:
        s = raw.strip()
        if is_separator_row(s):
            pipe_rows.append((True, []))
        elif s.startswith("|"):
            pipe_rows.append((False, split_md_row(s)))

    # Identify block starts: every row immediately preceding a separator row starts a new block
    blocks: list[list[list[str]]] = []
    cur_block: list[list[str]] = []
    for i, (is_sep, row) in enumerate(pipe_rows):
        if is_sep:
            continue
        next_is_sep = (i + 1 < len(pipe_rows)) and pipe_rows[i + 1][0]
        if next_is_sep and cur_block:
            blocks.append(cur_block)
            cur_block = []
        cur_block.append(row)
    if cur_block:
        blocks.append(cur_block)

    entries: dict[str, str] = {}
    for blk in blocks:
        code = None
        code_col = 0
        for row in blk:
            for ci, cell in enumerate(row[:2]):
                m = code_re.match(cell.strip())
                if m:
                    code = m.group(1)
                    code_col = ci
                    break
            if code:
                break
        if not code:
            continue
        frags: list[str] = []
        for row in blk:
            c1 = row[code_col + 1].strip() if code_col + 1 < len(row) else ""
            if c1 and not any(k in c1 for k in ("學習內容", "條目", "備註")):
                frags.append(c1)
        text = clean_cjk_text("".join(frags))
        if text:
            entries[code] = text
    return entries


def extract_dual_column_table_codes(
    focus_lines: list[str],
    code_re: re.Pattern[str],
    all_code_re: re.Pattern[str],
    stop_stage_re: re.Pattern[str],
) -> dict[str, str]:
    """Extract codes from multi-column Markdown tables tracking text columns cleanly."""
    entries: dict[str, list[str]] = {}
    # Map column index -> (code, finished_flag)
    col_active: dict[int, list[Any]] = {}

    header_noise = (
        "學習階段", "學習表現", "學習內容", "條目", "構面", "項目", "子項", "類別",
        "關鍵內涵", "第二學習階段", "第三學習階段", "說明", "主題", "跨科概念",
    )

    for raw in focus_lines:
        s = raw.strip()
        if not s or is_separator_row(s) or re.match(r"^\d{1,3}$", s):
            continue
        if re.match(r"^[（(][二三四][）)].*(?:國民中學|高級中等)", s):
            col_active.clear()
            continue

        if s.startswith("|"):
            cells = split_md_row(s)
            row_codes: list[tuple[int, str, str]] = []
            for idx, cell in enumerate(cells):
                for tok in re.findall(
                    r"(?:◎|\*)?(?:科議|資議|[音視表])?[A-Za-z0-9]{1,3}-(?:III|II|IV|I|V|Ⅰ|Ⅱ|Ⅲ|Ⅳ|Ⅴ|Ⅴc|Ⅴa)-\d+[a-z]?",
                    cell,
                ):
                    if stop_stage_re.match(tok):
                        col_active.pop(idx, None)
                        col_active.pop(idx + 1, None)
                    elif code_re.match(tok):
                        after = cell.split(tok, 1)[1].strip()
                        row_codes.append((idx, tok, after))
                    elif all_code_re.match(tok):
                        # Another category code (e.g. content code in arts while extracting perf) -> clear that col
                        col_active.pop(idx, None)
                        col_active.pop(idx + 1, None)

            if row_codes:
                # Register each newly found code to its text column
                used_text_cols: set[int] = set()
                for idx, code, after in row_codes:
                    entries.setdefault(code, [])
                    if after:
                        entries[code].append(after)
                        col_active[idx] = [code, after.endswith("。")]
                        used_text_cols.add(idx)
                    else:
                        # Text is in the next non-code column (idx + 1, or idx + 2 if idx + 1 is empty spacer)
                        text_col = idx + 1 if idx + 1 < len(cells) else idx
                        if text_col < len(cells) and not cells[text_col] and text_col + 1 < len(cells):
                            # Check next col doesn't hold another code
                            if not any(rc[0] == text_col + 1 for rc in row_codes):
                                text_col = text_col + 1
                        frag = cells[text_col].strip() if text_col < len(cells) else ""
                        if frag and not any(rc[1] in frag for rc in row_codes):
                            entries[code].append(frag)
                        col_active.pop(idx, None)
                        col_active[text_col] = [code, frag.endswith("。")]
                        used_text_cols.add(text_col)
                # Continue existing active columns not overwritten in this row
                for c_idx, state in list(col_active.items()):
                    if c_idx in used_text_cols or state[1]:
                        continue
                    if c_idx < len(cells):
                        frag = cells[c_idx].strip()
                        if frag and not any(k in frag for k in header_noise) and not all_code_re.search(frag):
                            entries[state[0]].append(frag)
                            if frag.endswith("。"):
                                state[1] = True
            else:
                for c_idx, state in list(col_active.items()):
                    if state[1]:
                        continue
                    if c_idx < len(cells):
                        frag = cells[c_idx].strip()
                        if frag and not any(k in frag for k in header_noise):
                            entries[state[0]].append(frag)
                            if frag.endswith("。"):
                                state[1] = True
        else:
            # Plain-text wrap line between table rows: attach only if exactly one column is still unfinished
            unfinished = [st for st in col_active.values() if not st[1]]
            if len(unfinished) == 1 and not any(k in s for k in header_noise) and not re.match(r"^[一二三四五六七八九十]、", s):
                # Do not swallow lines that contain another curriculum code
                if not all_code_re.search(s):
                    entries[unfinished[0][0]].append(s)
                    if s.endswith("。"):
                        unfinished[0][1] = True

    return {k: clean_cjk_text("".join(v)) for k, v in entries.items() if "".join(v).strip()}


def extract_linear_codes(
    focus_lines: list[str],
    code_re: re.Pattern[str],
    all_code_re: re.Pattern[str],
) -> dict[str, str]:
    """Extract codes from linear/plain-text or single-code-per-row sections."""
    entries: dict[str, list[str]] = {}
    current_code: str | None = None
    in_secondary = False

    # Preprocess: fix Math PDF quirk where text appears on line BEFORE standalone code line
    cleaned_lines: list[str] = []
    i = 0
    while i < len(focus_lines):
        s = focus_lines[i].strip()
        if (
            i + 1 < len(focus_lines)
            and re.match(r"^[nsrgafd]-(?:III|II|I|IV|V)-\d+$", focus_lines[i + 1].strip())
            and s
            and not all_code_re.match(s.split()[0])
            and not s.startswith(("第", "編碼", "（", "("))
            and not re.match(r"^\d{1,3}$", s)
        ):
            cleaned_lines.append(f"{focus_lines[i + 1].strip()} {s}")
            i += 2
            continue
        cleaned_lines.append(s)
        i += 1

    for s in cleaned_lines:
        if not s or is_separator_row(s) or re.match(r"^\d{1,3}$", s):
            continue
        if any(m in s for m in ["第四學習階段（國民中學", "第五學習階段（", "三、高級中等學校", "（二）國民中學", "（三）普通型高級中等"]):
            if not s.startswith(("1.", "2.", "編碼說明")):
                in_secondary = True
                current_code = None
                continue
        if any(m in s for m in ["二、學習內容", "一、學習表現", "（一）國民小學", "第一學習階段", "第二學習階段", "第三學習階段"]):
            if not s.startswith("編碼說明"):
                in_secondary = False
                current_code = None

        row_text = s
        if s.startswith("|"):
            cells = [c for c in split_md_row(s) if c]
            row_text = " ".join(cells)

        tokens = re.findall(
            r"(?:◎|\*)?(?:科議|資議|[音視表])?[A-Za-z0-9]{1,3}-(?:III|II|IV|I|V|Ⅰ|Ⅱ|Ⅲ|Ⅳ|Ⅴ|Ⅴc|Ⅴa)-\d+[a-z]?|[NSGRFD]-(?:[1-9]|1[0-2])-\d+",
            row_text,
        )
        matched_target = [t for t in tokens if code_re.match(t)]
        matched_other = [t for t in tokens if not code_re.match(t) and all_code_re.match(t)]

        if matched_target:
            code = matched_target[0]
            if code in entries and len("".join(entries[code])) > 8:
                current_code = None
                continue
            current_code = code
            entries.setdefault(code, [])
            after = row_text.split(code, 1)[1].strip()
            if len(tokens) > 1:
                for next_tok in tokens[1:]:
                    if next_tok in after:
                        after = after.split(next_tok, 1)[0].strip()
                        break
            if after:
                entries[code].append(after)
            continue

        if matched_other:
            current_code = None
            continue

        if in_secondary or not current_code:
            continue

        # Stop appending on section headers, category labels (e.g. "2.字詞", "a.健康知識", "A.生長"), or table headers
        if re.match(
            r"^(?:[一二三四五六七八九十]、|（[一二三四五六七八九十]）|[1-9]\.[\u4e00-\u9fff]|[a-zA-Z]\.[\u4e00-\u9fff]|表[一二三四五\d]|編碼|學習階段|學習表現|學習內容|主題|類別|備註|註：)",
            row_text,
        ):
            current_code = None
            continue

        # Stop if current entry already ended with 。 and next line looks like a short category label
        if entries[current_code] and entries[current_code][-1].endswith("。") and len(row_text) <= 10:
            current_code = None
            continue

        entries[current_code].append(row_text)

    return {k: clean_cjk_text("".join(v)) for k, v in entries.items() if "".join(v).strip()}


def extract_issues_19(src: Path) -> dict[str, Any]:
    """Extract elementary-stage (E) substance items for all 19 integrated issues cleanly."""
    path = src / "議題融入說明手冊(定稿版).md"
    lines = path.read_text(encoding="utf-8").splitlines()

    start = next((i for i, l in enumerate(lines) if i > 100 and "4.1" in l and "性別平等" in l), 0)
    end = next((i for i, l in enumerate(lines) if i > start and "5.議題融入式課程示例" in l), len(lines))
    chunk = lines[start:end]

    all_prefixes = "".join(p for _, p in ISSUES_19_META)
    e_code_re = re.compile(rf"\*?([{all_prefixes}])\s*E\s*(\d+)")
    ju_code_re = re.compile(rf"\*?[{all_prefixes}]\s*[JU]\s*\d+")

    collected: dict[str, dict[str, list[str]]] = {p: {} for _, p in ISSUES_19_META}
    active_prefix: str | None = None
    active_code: str | None = None
    text_col_idx: int | None = None
    done_current = False

    for raw in chunk:
        s = raw.strip()
        if not s or is_separator_row(s) or is_page_or_header_noise(s):
            continue
        if re.match(r"^\d+\s+", s) or s.startswith(("* ", "", "•")):
            active_code = None
            continue

        if s.startswith("|"):
            cells = split_md_row(s)
            merged = list(cells)
            # Repair split cells like `| 性 | E1 認識... |`
            for idx in range(len(merged) - 1):
                if merged[idx].lstrip("*") in all_prefixes and re.match(r"^E\s*\d+", merged[idx + 1]):
                    merged[idx + 1] = merged[idx].lstrip("*") + merged[idx + 1]
                    merged[idx] = ""

            found = False
            for idx, cell in enumerate(merged):
                m = e_code_re.search(cell)
                if m:
                    prefix, num = m.group(1), m.group(2)
                    # Fix known PDF superscript footnote stuck to 性E1 -> 性E12 before 性E2
                    if prefix == "性" and num == "12" and "性E1" not in collected["性"]:
                        num = "1"
                    code = f"{prefix}E{num}"
                    rest = cell[m.end():].strip()
                    m_ju = ju_code_re.search(rest)
                    if m_ju:
                        rest = rest[:m_ju.start()].strip()
                    active_prefix = prefix
                    active_code = code
                    done_current = False
                    collected[prefix].setdefault(code, [])
                    if rest:
                        collected[prefix][code].append(rest)
                        text_col_idx = idx
                        if rest.endswith("。"):
                            done_current = True
                    elif idx + 1 < len(merged):
                        nxt = merged[idx + 1].strip()
                        if nxt and not ju_code_re.search(nxt):
                            collected[prefix][code].append(nxt)
                            if nxt.endswith("。"):
                                done_current = True
                        text_col_idx = idx + 1
                    else:
                        text_col_idx = idx
                    found = True
                    break

            if not found and active_prefix and active_code and not done_current and text_col_idx is not None:
                if text_col_idx < len(merged):
                    frag = merged[text_col_idx].strip()
                    if frag and not ju_code_re.search(frag):
                        collected[active_prefix][active_code].append(frag)
                        if frag.endswith("。"):
                            done_current = True
        else:
            # Handle occasional wrapped sentence line directly under a pipe row (only if short ending with 。)
            if active_prefix and active_code and not done_current and len(s) <= 20 and s.endswith("。") and not ju_code_re.search(s):
                collected[active_prefix][active_code].append(s)
                done_current = True

    issues_out = []
    for title, prefix in ISSUES_19_META:
        raw_map = collected[prefix]
        items = []
        for code in sorted(raw_map.keys(), key=lambda c: int(re.sub(r"\D+", "", c) or "0")):
            text = clean_cjk_text("".join(raw_map[code]))
            # Strip accidental trailing J/U fragment
            text = re.sub(r"[A-Za-z]\d+.*$", "", text).strip()
            if len(text) >= 4:
                items.append({"code": code, "text": text})
        entry: dict[str, Any] = {
            "issue": title,
            "prefix": prefix,
            "count": len(items),
            "items": items,
        }
        if prefix in ("科", "資") and not items:
            entry["note"] = "依教育部規定，國小科技教育與資訊教育學習重點請直接參照 tech_info_elem.json（科議／資議 編碼）。"
        issues_out.append(entry)

    return {
        "source": "議題融入說明手冊(定稿版).md",
        "total_issues": len(issues_out),
        "total_items": sum(i["count"] for i in issues_out),
        "issues": issues_out,
    }


def build_subject(src: Path, spec: dict[str, Any]) -> dict[str, Any]:
    path = src / spec["guideline"]
    lines = path.read_text(encoding="utf-8").splitlines()
    core_items = extract_core_competencies_e(lines, spec["core_prefix"])

    focus_lines = extract_section_focus_lines(lines, spec["key"])
    perf_re = re.compile(spec["perf_re"])
    cont_re = re.compile(spec["cont_re"])
    all_code_re = re.compile(
        r"(?:◎|\*)?(?:科議|資議|[音視表])?[A-Za-z0-9]{1,3}-(?:III|II|IV|I|V|Ⅰ|Ⅱ|Ⅲ|Ⅳ|Ⅴ|Ⅴc|Ⅴa)-\d+[a-z]?|[NSGRFD]-(?:[1-9]|1[0-2])-\d+"
    )
    stop_stage_re = re.compile(r"^[A-Za-z0-9]{1,3}-(?:IV|V|Ⅳ|Ⅴ)-\d+")

    if spec["perf_mode"] == "dual_table":
        perf_map = extract_dual_column_table_codes(focus_lines, perf_re, all_code_re, stop_stage_re)
    else:
        perf_map = extract_linear_codes(focus_lines, perf_re, all_code_re)

    if spec["key"] == "math":
        cont_map = extract_math_content_blocks(focus_lines)
    elif spec["cont_mode"] == "dual_table":
        cont_map = extract_dual_column_table_codes(focus_lines, cont_re, all_code_re, stop_stage_re)
    else:
        cont_map = extract_linear_codes(focus_lines, cont_re, all_code_re)

    def to_list(mp: dict[str, str]) -> list[dict[str, Any]]:
        out = []
        for code, text in mp.items():
            stage, grades = infer_stage_and_grades(code)
            out.append({
                "code": code,
                "stage": stage,
                "grades": grades,
                "text": text,
            })
        return out

    perf_list = to_list(perf_map)
    cont_list = to_list(cont_map)

    return {
        "subject_key": spec["key"],
        "domain": spec["domain"],
        "subject": spec["subject"],
        "aliases": spec["aliases"],
        "grades": spec["grades"],
        "source_guideline": spec["guideline"],
        "source_handbook": spec["handbook"],
        "counts": {
            "core_competencies": len(core_items),
            "learning_performance": len(perf_list),
            "learning_content": len(cont_list),
        },
        "core_competencies": core_items,
        "learning_performance": perf_list,
        "learning_content": cont_list,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Build elementary 108 curriculum JSON indexes from MOE Markdown files.")
    parser.add_argument("--source", required=True, help="Directory containing MOE curriculum Markdown files")
    parser.add_argument(
        "--out",
        default=str(Path(__file__).resolve().parent.parent / "references" / "curriculum"),
        help="Output directory for generated JSON indexes",
    )
    args = parser.parse_args()

    src = Path(args.source).expanduser().resolve()
    out = Path(args.out).expanduser().resolve()
    if not src.exists():
        print(f"ERROR: source directory not found: {src}", file=sys.stderr)
        return 1

    out.mkdir(parents=True, exist_ok=True)

    general_data = {
        "source": "(111學年度實施)十二年國教課程綱要總綱.md",
        "stages": {
            "I": {"label": "第一學習階段", "grades": [1, 2], "roman": "Ⅰ"},
            "II": {"label": "第二學習階段", "grades": [3, 4], "roman": "Ⅱ"},
            "III": {"label": "第三學習階段", "grades": [5, 6], "roman": "Ⅲ"},
        },
        "core_competencies": GENERAL_CORE_COMPETENCIES,
    }
    (out / "general_core.json").write_text(json.dumps(general_data, ensure_ascii=False, indent=2), encoding="utf-8")

    summary = []
    for spec in SUBJECT_SPECS:
        data = build_subject(src, spec)
        (out / f"{spec['key']}.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        summary.append({
            "key": spec["key"],
            "subject": spec["subject"],
            **data["counts"],
        })

    issues_data = extract_issues_19(src)
    (out / "issues_19.json").write_text(json.dumps(issues_data, ensure_ascii=False, indent=2), encoding="utf-8")

    manifest = {
        "schema_version": "1.0",
        "subjects": summary,
        "issues_19_total_items": issues_data["total_items"],
    }
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
