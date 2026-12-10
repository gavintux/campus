# Changelog

本專案遵循 [Semantic Versioning](https://semver.org/)，並於每個版本清楚標註升級動作建議：
- `🆕 新增`：新增 Skill、範本或目錄（升級時請執行 `npx skills add gavintux/campus` 與 `cp -rn` 補齊）
- `🔄 優化`：既有 Skill 規則或腳本更新（執行 `npx skills update` 即可）
- `🧩 欄位`：新增選用 YAML 屬性（所有腳本保證向下相容，舊筆記無須強迫改寫）

---

## [1.0.0] - 2026-12-10

國小教師版 `campus` 首次完整釋出（適配標準 PARA × Karpathy LLM-Wiki × `gavintux/skills` 通用技能）。

### 🆕 新增 Skills（共 7 個）
- **`campus-quick-capture`**：課間 30 秒隨記彙整與多點分流（附 `scan_campus_inbox.py`，支援學生名冊同音校準與安全封存）。
- **`campus-lesson-prep`**：國小智慧備課、108 課綱正式教案、跨領域校訂（彈性學習）課程規劃、跨學期教材增修與科任多班進度表；內建 **14 份精煉教育部國小 108 課綱索引（303.5 KB，11 科＋總綱＋19 項議題）** 與 `lookup_curriculum.py`（支援 `--subjects` 跨領域聯查及本機《課程手冊》深度摘錄）及可重跑萃取腳本 `build_curriculum_index.py`。
- **`campus-curriculum-plan`**：學校年度總體課程計畫管理工具（附 `curriculum_plan_tool.py`），支援 `scan-folder`（零寫死偵測任意學校課程計畫資料夾）、`import`（支援小數週節數 `0.5`/`1.5`/`2.5` 與學期總節數換算）、`validate`（108 總綱表 4 法定節數＋彈性四類差異化檢核）、`rollover`（跨學年度滾動升版）與 `export`（送審 Markdown／Excel CSV／公開週知獨立 HTML）。
- **`campus-student-log`**：開學名冊 CSV 批次建檔（附 `import_roster_csv.py`、`find_student.py`，支援實名／座號代號雙模式）、優勢視角課堂觀察與科任→導師回報摘要。
- **`campus-parent-comm`**：親師溝通副駕駛（共用《我的寫作風格憲法》，情緒降溫＋多語氣去官腔草稿）、去識別化班級週報與家校追蹤留痕。
- **`campus-student-insight`**：跨學期學生縱貫成長畫像、給孩子的自我覺察對話引導卡、親師會談一頁懶人包與去罐頭味期末評語。
- **`campus-teaching-review`**：週／段考／學期末復盤（收穫心態置頂、課題分離防教師倦怠、隱形學生雷達檢核）與強制去識別化 `wiki/` 教育智慧蒸餾。

### 🆕 新增範本、Bases 儀表板與匿名範例
- **`templates/Campus/`（16 份）**：涵蓋完整合體版 `agent.md`（Karpathy LLM-Wiki × PARA × 兒少隱私四級紅線）、`agent-campus-snippet.md`、`wiki-index-template.md`、`wiki-log-template.md`、`TeacherProfile`（支援導師／科任／混合模式與學校願景）、`Teaching Principles`、`Student`、`Class`、`Lesson`、`Lesson Plan 108`、`School-Based Course`、`School Curriculum Plan`、`ParentComm`、`CampusCapture`、`TeachingWiki`、`Teaching-Review`。
- **`templates/Bases/`（5 張）**：`Students_Care_Radar.base`（隱形學生關懷雷達）、`Lessons_Iteration.base`、`ParentComms_Followup.base`、`Classes_Overview.base`、`Teaching_Wiki.base`。
- **`examples/`（4 份）**：`demo-roster.csv`、`demo-curriculum-plan.csv`、`sample-lesson.md`、`sample-capture.md`。
- **隱私防呆**：`.gitignore` 預設忽略學生檔案、親師溝通、班級經營與課間隨記目錄。
