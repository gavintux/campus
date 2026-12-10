---
name: campus-quick-capture
description: Scan elementary classroom quick-capture notes and voice transcripts in 00inbox/campus/ (or direct spoken notes in chat), calibrate student names against the class roster to fix voice homophone errors, split a single note into multi-target updates (student profiles, class logs, lesson micro-reviews, and parent communication items), preview before writing, and safely archive processed inbox files. 掃描課間隨記收件匣（00inbox/campus/）或對話口述內容，透過學生名冊自動校正語音同音錯字，將一段課間隨記智慧拆條並多點分流至學生檔案、班級主檔、教案復盤與親師聯絡紀錄，寫入前呈現分流預覽確認，完成後安全封存原檔。當使用者提到「整理課間隨記」「分流隨記」「記一下剛才上課」「處理教學收件匣」「campus capture」時啟用。
version: 1.0.0
triggers:
  - 整理課間隨記
  - 分流隨記
  - 記一下剛才上課
  - 處理教學收件匣
  - campus capture
---

# Campus Quick Capture（課間 30 秒隨記彙整與多點分流）

專為「下課只有 10 分鐘」的國小教師設計：老師只需口述或隨手打一段包含多位學生、班級狀況、教案卡關點與家長訊息的碎片文字，本技能會自動校正學生姓名並拆條分流到正確的檔案，絕不遺漏任何珍貴的現場觀察。

目標 Vault 預設為當前工作目錄（或依使用者指定／環境變數 `OBSIDIAN_VAULT` 為準）。

---

## 執行流程（SOP）

### 步驟 0：讀取教師脈絡與掃描收件匣

1. 若來源為 `00inbox/campus/`，執行掃描腳本（支援 `--date YYYY-MM-DD` 篩選指定日期，不加 `--date` 則掃描所有待處理檔）：
   ```bash
   python3 <skill_dir>/scripts/scan_campus_inbox.py --vault "<vault_root>"
   ```
   - 腳本會一次回傳：
     - `teacher_profile`（`role_mode`、`privacy_mode`、`homeroom_class`、`subjects`）
     - `pending_notes`（`00inbox/campus/` 內待處理的 `.md` 內容與日期）
     - `entity_index`（現有學生清單＋`aliases`、現有班級清單、現有教案清單、姓名防語音誤識表）
2. 若使用者直接於對話中口述一段課間觀察（例如「記一下剛才上課：...」），同樣可先執行 `scan_campus_inbox.py --vault "<vault_root>" --index-only` 取得 `entity_index` 與 `teacher_profile` 進行校準。
3. **空值防呆**：若 `00inbox/campus/` 無待處理筆記且對話未提供口述內容，簡短回報無待處理課間隨記並結束流程。

---

### 步驟 1：姓名與專名校準（防語音同音誤識）

- 優先對照 `我的教師檔案.md` 中的「學生姓名防語音誤識對照表」與 `entity_index.students` 的姓名／`aliases` 進行校準（例如把語音誤辨的「王曉明」校正為「王小明」、「張阿弘」校正為「張阿宏」）。
- 若遇無法確定正字的人名或專名，保留原音並標註 `[待核對]`，絕不自行猜測拼湊。

---

### 步驟 2：多點語意拆條與角色適配（Multi-Target Routing）

將單一隨記中混雜的資訊，自動拆分為 4 類目標寫入項目：

1. **學生個別觀察／亮點（→ `02領域/學生檔案/...`）**：
   - 嚴守**優勢視角**與**客觀事實**：主動標記 `[亮點]` `[學習]` `[人際]` `[情緒]` `[師生晤談]` `[親師]`。
   - **導師模式（`homeroom`）**：自動對應本班學生檔案，預計同步更新 YAML 的 `last`、`interaction_dates`（若涉親師聯絡亦更新 `last_parent_contact`）。
   - **科任模式（`subject`）**：若隨記提到的學生**已有**個人檔案，分流至該生檔案；若**尚無**個人檔案，於預覽中提供選項「**(A) 記在班級主檔即可**（預設減負擔）」或「**(B) 為此生新建重點關注檔案**」。
2. **班級氛圍／班務事件（→ `02領域/班級經營/<班級>.md`）**：
   - 班級整體表現、分組互動、秩序變化、班會與行政提醒。
3. **教案課後微復盤／增修提醒（→ 對應教案檔）**：
   - 提到「哪一題學生卡關」、「哪個例子很有效」、「下次要換成什麼」→ 分流至該教案的 `## 五、歷年授課復盤與增修紀錄`，並詢問是否將 YAML `needs_revision` 設為 `true`。
4. **親師溝通待辦／紀錄（→ 學生主檔或獨立 `ParentComm` 檔）**：
   - 日常短訊追加於學生主檔並更新 `last_parent_contact`；若需老師回覆家長，主動提示「確認分流後可呼叫 `campus-parent-comm` 幫您擬回覆草稿」。

---

### 步驟 3：輸出分流預覽表（強制人類確認關卡）

寫入任何實名檔案前，**必須**先呈現精簡預覽表，待老師確認（或微調分類／修正人名）後才動手寫入：

```markdown
### 📋 課間隨記多點分流預覽（共 N 條）

- **語音校準**：`王曉明 → 王小明`、`張阿弘 → 張阿宏`

| # | 目標類型 | 目標檔案 | 建議寫入內容摘要 | YAML 連動更新 |
| :-: | :--- | :--- | :--- | :--- |
| 1 | 學生檔案 | `02領域/學生檔案/115-502班/502-01_王小明.md` | `[亮點]` 用畫披薩圖幫同學講懂分數除法，主動舉手；`[親師]` 媽媽來訊提到家裡作業拖到 21:30 | `last`、`last_parent_contact`、`interaction_dates` |
| 2 | 學生檔案 | `02領域/學生檔案/115-502班/502-03_張阿宏.md` | `[情緒][亮點]` 浮躁時改請協助收發小白板立刻定下來並整理整齊 | `last`、`interaction_dates` |
| 3 | 教案增修 | `01專案/115-1_備課教案/數學/五上-U03-分數除法.md` | 第三題彩帶應用題單位易混淆，下次改用「倒果汁」情境 | `needs_revision: true`、`updated` |

> 請確認是否依上述分流寫入並封存原始隨記？（可直接回覆「確認」、指定調整項目，或補充想一起請 `campus-parent-comm` 擬回覆草稿）
```

---

### 步驟 4：寫入目標檔案並安全封存（絕不刪除原檔）

老師確認後：
1. 依預覽將各條內容**增量追加**至目標檔案（嚴禁覆蓋既有內容），同步更新對應 YAML 屬性。
2. 執行封存指令將已處理的 `00inbox/campus/` 筆記安全移至 `00inbox/_archive/campus/YYYY-MM/`：
   ```bash
   python3 <skill_dir>/scripts/scan_campus_inbox.py \
     --vault "<vault_root>" \
     --archive "<file1>" ["<file2>"]
   ```
3. 回報實際寫入的檔案清單、封存位置，以及（若有待回覆家長訊息）提醒是否接著啟動 `campus-parent-comm`。

---

## 邊界分工提醒

- 一般非課務的個人閱讀、生活靈感（位於 `00inbox/` 根目錄）→ 交由 `gavintux/skills` 的 `obsidian-daily-review` 處理，本技能只掃描 `00inbox/campus/`，兩者互不干擾。
