---
name: campus-curriculum-plan
description: Manage annual Taiwan elementary school overall curriculum plans (學校總體課程計畫) in an Obsidian Vault. Supports importing previous/current year plans from CSV or Markdown, validating Grade 1-6 statutory weekly periods against MOE 108 General Guidelines (Table 4), detecting and filling missing school-based (elastic learning) course fields via lookup_curriculum.py, rolling plans over to the next academic year, and exporting both review-submission bundles (Markdown + Excel-ready CSV) and clean public-notice HTML pages for school websites and parents. 管理國小學校年度總體課程計畫：支援匯入既有課程計畫、依據教育部 108 總綱（表 4）自動檢核 1–6 年級各領域與彈性學習法定節數、偵測並一鍵補齊校訂課程缺漏欄位、滾動升版至下學年度，並匯出「課發會／教育局處送審彙整包（Markdown＋CSV）」與「校網發佈週知公告頁（獨立 HTML）」。當使用者提到「匯入課程計畫」「檢核領域節數」「補齊校訂課程資料」「升版下年度課程計畫」「匯出課程計畫送審」「發佈課程計畫公告」時啟用。
version: 1.0.0
triggers:
  - 匯入課程計畫
  - 檢核領域節數
  - 補齊校訂課程資料
  - 升版下年度課程計畫
  - 匯出課程計畫送審
  - 發佈課程計畫公告
---

# Campus Curriculum Plan（學校年度課程計畫匯入、節數檢核、升版與送審匯出）

專為國小教學組長、課發會成員與備課社群設計，把每年 5–7 月最耗神的「學校總體課程計畫送審與公告」變成**可版本追蹤、自動驗證法定節數、一鍵補齊校訂課程、雙軌匯出送審與公開週知**的標準工作流。

目標 Vault 預設為當前工作目錄（或依使用者指定／環境變數 `OBSIDIAN_VAULT` 為準）。

---

## 內建 108 總綱國小法定每週節數基準（表 4）

| 學習階段 | 年級 | 國語文 | 本土語／手語／新住民 | 英語文 | 數學 | 生活 | 社會 | 自然 | 藝術 | 綜合 | 健體 | 部定小計 | 校訂彈性範圍 | 每週總節數 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 第一學習階段 | 1–2 | 6 | 1 | 0 | 4 | 6 | 0 | 0 | 0 | 0 | 3 | **20** | **2–4** | **22–24** |
| 第二學習階段 | 3–4 | 5 | 1 | 1 | 4 | 0 | 3 | 3 | 3 | 2 | 3 | **25** | **3–6** | **28–31** |
| 第三學習階段 | 5–6 | 5 | 1 | 2 | 4 | 0 | 3 | 3 | 3 | 2 | 3 | **26** | **4–7** | **30–33** |

> 另支援檢核：各年級「校訂課程分項每週節數加總」必須與該年級規劃的彈性學習總節數一致；每節 40 分鐘；統整性探究課程須跨領域／議題且不得變相補習。

---

## 五大標準作業流程（SOP）

> **核心設計原則（一校一特色，絕不寫死校訂課程）**：每間國小的校訂課程名稱、校本課程軸（`course_axis`）、彈性節數配比（含 `0.5`／`1.5`／`2.5` 節小數或學期 `10`/`20`/`30` 節）與送審資料夾檔名皆不相同。本技能一律採**動態掃描＋動態欄位**設計，不假設任何固定校名或課程名稱。

### 流程 0｜掃描任意學校課程計畫資料夾（`scan-folder`，最推薦起手式）

適用情境：老師手邊已有學校去年度／現行課程計畫整個資料夾（例如已轉成 Markdown 的願景分析、節數表、彈性課程分配表、1–6 年級校訂教案與各領域進度表）。

1. **執行通用資料夾偵測（自動排除 `(1).md` 重複下載檔）**：
   ```bash
   python3 <skill_dir>/scripts/curriculum_plan_tool.py scan-folder \
     --folder "<學校課程計畫 Markdown 資料夾路徑>" \
     --out-csv "<選填：輸出草擬 CSV 路徑>"
   ```
2. 腳本會依**內容特徵**自動辨識各檔角色（`vision_and_framework_doc`、`period_table_doc`、`elastic_allocation_doc`、`elastic_plans_doc`、`domain_schedule_doc`、`statutory_and_subplan_doc`），並從節數分配表自動抽出 1–6 年級部定節數與四類彈性每週節數（完整支援 `0.5`／`1.5`／`2.5` 節）。
3. **互動式校準該校專屬校訂架構**：
   - Agent 接著讀取偵測到的 `vision_and_framework_doc`、`elastic_allocation_doc` 與 `elastic_plans_doc` 摘要，抽出**該校專屬的學校願景、校本課程軸（`course_axis`）、各年級校訂方案與法定宣導時數**，填入草擬 CSV 並呈現預覽供老師確認後，進入流程 1 正式匯入 Vault！

---

### 流程 1｜匯入既有課程計畫（`import`）

適用情境：將流程 0 校準完成的 CSV（或學校自行整理的標準 CSV，支援 `weekly_periods` 小數與 `semester_periods` 學期總節數自動換算）匯入 Obsidian Vault 的 `01專案/<學年度>_學校課程計畫/`。

1. **先執行乾跑預覽（Dry Run）**：
   ```bash
   python3 <skill_dir>/scripts/curriculum_plan_tool.py import \
     --vault "<vault_root>" \
     --csv "<path/to/plan.csv>" \
     --year 115 \
     --school "<學校名稱>" \
     --vision "探索,關懷,健康,國際" \
     --dry-run
   ```
2. 向老師預覽預計建立的檔案（`00_學校總體課程計畫總覽.md`、`plan_config.json`、`01_各年級領域與彈性節數分配表.md` 及 `校訂課程/*.md`）與既有檔案略過狀態，確認後移除 `--dry-run` 正式匯入。
3. **不覆蓋原則**：已存在的校訂課程筆記絕不覆蓋，保留老師已編修的心血。

---

### 流程 2｜法定節數合規檢核與校訂缺漏補齊（`validate` + 補齊）

1. **執行合規與完整性掃描**：
   ```bash
   python3 <skill_dir>/scripts/curriculum_plan_tool.py validate \
     --vault "<vault_root>" \
     --year 115
   ```
2. 工具會回傳結構化 JSON 報告：
   - `period_checks`：逐年級比對 108 總綱（表 4）各領域法定節數、部定總節數、彈性範圍（支援 `0.5`／`1.5`／`2.5` 小數與學期總節數換算）、每週總節數，以及「校訂課程分項節數加總 vs. 該年級彈性總節數」是否吻合。
   - `school_based_gaps`（**依彈性四類差異化檢核**）：
     - `統整性主題/專題/議題探究` → 檢核願景、跨領域、核心素養、學習表現、融入議題、UbD 大概念與 GRASPS 表現任務；
     - `社團活動與技藝`／`特殊需求領域` → 檢核願景、核心素養與內文完整度（不強求 GRASPS）；
     - `其他類`（如法定宣導活動） → 檢核願景、對應法定議題與宣導時數（不強求跨領域領綱與 GRASPS）。
3. **直接補齊校訂課程資料**：
   - 針對 `school_based_gaps` 中有缺漏的校訂課程，立即呼叫 `campus-lesson-prep` 的 `scripts/lookup_curriculum.py --subjects "<跨領域>" --grade <年級> --query "<主題>" --issues "<議題>"` 取得教育部 108 課綱原文編碼，逐一補齊缺少區塊並於寫入前提供預覽確認！
   - 補齊完成後，再跑一次 `validate` 確認 `all_passed: true`。

---

### 流程 3｜滾動升版至下學年度（`rollover`）

適用情境：每年 5–7 月準備下學年度送審課程計畫（例如 `115` → `116` 學年度）。

1. **乾跑預覽升版差異**：
   ```bash
   python3 <skill_dir>/scripts/curriculum_plan_tool.py rollover \
     --vault "<vault_root>" \
     --from-year 115 \
     --to-year 116 \
     --dry-run
   ```
2. 確認後移除 `--dry-run` 執行：
   - 完整保留 `01專案/115_學校課程計畫/` 歷史存檔絕不改動。
   - 新建 `01專案/116_學校課程計畫/`，自動將所有檔案的 `school_year` 升版為 `116-1`／`116-2`，將校訂課程標註 `needs_revision: true`（提醒團隊依據本年度「歷年實施復盤紀錄」滾動調整版本與單元），並同步更新 `plan_config.json`。

---

### 流程 4｜一鍵匯出「送審彙整包」與「公開週知公告頁」（`export`）

適用情境：所有節數與校訂資料檢核通過後，一次產出「**送課發會／教育局處審查版**」與「**校網公告／家長週知版**」。

```bash
python3 <skill_dir>/scripts/curriculum_plan_tool.py export \
  --vault "<vault_root>" \
  --year 116
```

匯出位置預設為 `01專案/116_學校課程計畫/exports/`，一次產出 3 份即用成品：
1. **`116學年度_學校總體課程計畫_送審彙整.md`**：整合學校願景、1–6 年級法定節數檢核總表、部定各年級選用版本與節數、以及全校校訂課程完整計畫與 108 課綱對照表（可直接透過 Pandoc／Typora／Obsidian 匯出為 Word 或 PDF 送審）。
2. **`116學年度_各年級節數總表.csv`**：UTF-8 BOM 編碼，Excel 開啟零亂碼，方便填報縣市線上課程計畫系統。
3. **`116學年度_課程計畫公告頁.html`**：獨立單檔、RWD 響應式網頁（免任何外部 CDN），呈現學校願景、1–6 年級學習節數分配、教科書版本與校訂特色課程亮點，並**自動剔除對內復盤備忘與敏感資訊**，可直接上架校網發佈週知。

---

## 邊界分工提醒

- **將外部 Word／PDF／Excel 舊年度課程計畫轉為 Markdown** → 先以 `gavintux/skills` 的 `vault-file-importer` 匯入 `03資料/課綱與教材/`，再整理匯入本工具。
- **深入設計單門校訂課程內容或下鑽成 40 分鐘單節詳細教案** → 交由 `campus-lesson-prep`（模式 A／D）搭配 `lookup_curriculum.py` 完成。
