---
name: campus-student-log
description: Manage elementary school student growth profiles in an Obsidian vault with batch CSV roster import (supporting real-name and code-name privacy modes), duplicate prevention, strength-based observation and mentoring timeline logging, and subject-to-homeroom teacher handoff summaries. 管理國小學生縱貫成長檔案：支援開學名冊 CSV 一鍵批次建檔（含實名／座號代號雙模式與防重檢查）、優勢視角課堂觀察與師生晤談追加，以及科任老師給導師的課堂觀察精簡回報。當使用者提到「批次匯入學生名冊」「匯入班級名單」「新增學生」「記錄學生觀察」「記錄師生晤談」「整理給導師的回報」時啟用。
version: 1.0.0
triggers:
  - 批次匯入學生名冊
  - 匯入班級名單
  - 新增學生
  - 記錄學生觀察
  - 記錄師生晤談
  - 整理給導師的回報
---

# Campus Student Log（國小學生建檔、優勢觀察與科任回報）

將零散的課堂觀察與師生對話，穩定累積為**優勢視角（Strength-Based）**的學生縱貫成長檔案，讓導師與科任老師都能無痛建檔、絕不重複分裂，並自動驅動 `Students_Care_Radar.base` 隱形學生關懷雷達。

目標 Vault 預設為當前工作目錄（或依使用者指定／環境變數 `OBSIDIAN_VAULT` 為準）。

---

## 第零步：讀取教師檔案（每次必讀）

執行前先讀取：
1. `02領域/AboutMe/Context/我的教師檔案.md`（確認 `role_mode`、`privacy_mode`、`school_year`、`homeroom_class`、`teaching_classes`）
2. 若檔案不存在，先提示並協助從 `Templates/Campus/TeacherProfile Template.md` 建立，或詢問本次為導師／科任模式。

---

## 核心原則（不可違反）

1. **優勢視角優先**：記錄學生事件時，即使起因是狀況或分心，也要主動確認「當時什麼方法有效？孩子有哪個小亮點？」，避免學生檔案變成「違規記點簿」。
2. **客觀事實、不貼標籤**：寫「上課離座三次，改請他幫忙收白板後專注 15 分鐘」，不寫「愛搗蛋、坐不住、故意干擾」。
3. **同一位學生絕不重複建檔**：寫入前一律先執行 `scripts/find_student.py` 比對 `student_code`、姓名與 `aliases`。
4. **寫入前強制預覽確認**：任何批次建檔或單筆追加，先輸出精簡預覽供老師確認再寫入。
5. **三級輔導高敏防呆**：若內容涉及特教鑑定細節、家暴、性平、自傷等高度敏感兒少保護資料，提醒老師於本機檔案僅記錄「客觀行為日期與校內法定通報／轉介輔導室狀態」，詳細紀錄留存校內法定保密系統。

---

## 三大工作模式

### 模式 A｜開學名冊 CSV 一鍵批次建檔

適用情境：開學初（導師建全班 20–30 人，或科任匯入重點關注名單）。

1. **先跑乾跑預覽（Dry Run）**：
   ```bash
   python3 <skill_dir>/scripts/import_roster_csv.py \
     --vault "<vault_root>" \
     --csv "<path/to/roster.csv>" \
     --dry-run
   ```
   - 腳本會自動讀取 `我的教師檔案.md` 的 `privacy_mode`（`real_name` 產出 `502-01_王小明.md`；`code_name` 產出 `502-01.md`）與 `school_year`，亦可透過 `--privacy-mode` / `--school-year` 覆寫。
   - **防重複保護**：若 Vault 中已存在相同 `student_code` 的檔案，自動標記為 `SKIP (exists)`，**絕不覆蓋**既有縱貫紀錄！
   - 若為國小兩年升年級（例如 `115-1` → `115-2`），已存在的學生檔僅需於 YAML 的 `school_years` 陣列追加新學期，保留完整歷史脈絡。
2. **向老師展示預覽清單**（預計新建人數、略過已存在人數、目標路徑與隱私模式），確認後移除 `--dry-run` 執行正式建檔。
3. **同步防語音誤識表**：可加 `--sync-profile` 自動將新匯入學生的 `student_code`、姓名與 `aliases` 補入 `02領域/AboutMe/Context/我的教師檔案.md` 的「學生姓名防語音誤識對照表」，供 `campus-quick-capture` 使用。

---

### 模式 B｜單筆課堂觀察與師生晤談追加

適用情境：老師口述或輸入某位學生的課堂表現、亮點行為、同儕互動或師生談話。

1. **查找目標學生**：
   ```bash
   python3 <skill_dir>/scripts/find_student.py --vault "<vault_root>" --query "<姓名或座號>"
   ```
   - **命中既有學生** → 走追加模式。
   - **未命中（新學生）**：
     - **導師模式**：提示是否立即依 `Templates/Campus/Student Template.md` 建立新檔。
     - **科任模式**：詢問「(A) 僅記錄在該班級主檔 `02領域/班級經營/<班級>.md`？（降低維護負擔）」或「(B) 為此生新建重點關注個人檔？」。
2. **整理為結構化時間軸項目**：
   - 依性質標註標籤：`[亮點]` `[學習]` `[人際]` `[情緒]` `[師生晤談]` `[親師]`。
   - 預覽將更新的欄位：
     - YAML：`updated`、`last`（更新為本次互動日期 `YYYY-MM-DD`）、`interaction_dates`（若該日期尚未在清單中則追加）、視需要補充 `strengths` 或調整 `care_level`。
     - 內文：追加至 `## 觀察、晤談與親師時間軸`。
3. **預覽確認後寫入**。

---

### 模式 C｜科任 → 導師課堂觀察回報（科任／混合模式專屬）

適用情境：科任老師想把某生近期在自然／英語／體育／資訊等課堂的表現，快速整理成簡短友善的訊息回報給該班導師。

1. 查詢該生近期紀錄（或班級主檔中提及該生的段落）與班級檔的 `homeroom_teacher`。
2. 產出 **3～5 句、具同理心且不增加導師負擔** 的回報草稿：
   - 先講 1 個具體亮點或可愛表現（建立正向連結）；
   - 再講客觀觀察到的課堂狀況與科任端已嘗試的方法；
   - 最後溫和詢問導師是否知道有效的安撫／引導方式（合作姿態，不甩鍋）。
3. 確認後詢問是否同步留痕於學生檔或班級檔。

---

## 邊界分工提醒

- **課間一整段語音同時提到多位學生＋教案＋班級** → 交給 `campus-quick-capture` 做多點分流。
- **回覆家長訊息、寫班級週報或處理親師情緒張力** → 交給 `campus-parent-comm`。
- **跨學期縱貫分析、學生自我覺察對話引導卡、期末評語** → 交給 `campus-student-insight`。
