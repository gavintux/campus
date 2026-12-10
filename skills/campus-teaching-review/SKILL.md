---
name: campus-teaching-review
description: Run periodic reflection reviews aligned with the elementary school calendar (weekly, post-exam, and end-of-semester) with Gain-Before-Gap, single-issue AAR, Adlerian separation of tasks to prevent teacher burnout, care-radar checkups, and mandatory de-identified wisdom distillation into the LLM-Wiki knowledge base. 依據國小學期節奏（每週、段考後、學期末）執行教學與班級經營閉環復盤：結合收穫心態置頂、一事深盤、阿德勒課題分離（防教師倦怠）、隱形學生關懷雷達檢核，並將實戰洞見強制去識別化後增量蒸餾寫入 wiki/ 教育智慧庫。當使用者提到「教學週復盤」「段考復盤」「學期末復盤」「復盤本週教學」「蒸餾教學智慧」時啟用。
version: 1.0.0
triggers:
  - 教學週復盤
  - 段考復盤
  - 學期末復盤
  - 復盤本週教學
  - 蒸餾教學智慧
---

# Campus Teaching Review（教師週期復盤與去識別化智慧蒸餾）

讓老師每天累積的備課、班經、親師與輔導紀錄，不只是過去式的流水帳，而是透過有節奏的輕量復盤，一方面**幫老師減壓防倦怠**，另一方面把現場經驗**去識別化蒸餾進 `wiki/`**，隨年資長成老師一輩子帶得走的教育智慧庫。

目標 Vault 預設為當前工作目錄（或依使用者指定／環境變數 `OBSIDIAN_VAULT` 為準）。

---

## 週期模式與輸出路徑

| 模式（Scope） | 觸發範例 | 聚焦重點 | 輸出路徑 |
| :--- | :--- | :--- | :--- |
| **Weekly（每週五）** | `教學週復盤`、`復盤本週教學` | 本週教學亮點、隱形學生雷達抽檢、1 件班經／親師深盤、下週 1～3 項最小行動 | `Notes/Review-Campus-{{YYYY-Www}}.md` |
| **Exam（段考後）** | `段考復盤`、`期中考復盤` | 各單元學生迷思盤點、待增修教案清單（`needs_revision`）、扶助與延伸策略調整 | `Notes/Review-Campus-{{SCHOOL_YEAR}}-Exam{{N}}.md` |
| **Semester（學期末）** | `學期末復盤` | 整學期教學與帶班演化、班級成長弧線、常青教案升級（`🌞 → 🌲`）、重大教育智慧沉澱 | `Notes/Review-Campus-{{SCHOOL_YEAR}}-End.md` |

---

## 執行流程（SOP）

### 步驟 1：前置檢查與脈絡盤點
1. 讀取基準文件：
   - `02領域/AboutMe/Context/我的教師檔案.md`（確認 `role_mode`、`care_radar_days`、`school_year`）
   - `02領域/AboutMe/Judgment/我的教育理念與帶班原則.md`
   - `02領域/AboutMe/Judgment/我的寫作風格憲法.md`
2. 檢查 `00inbox/campus/` 是否仍有未分流的課間隨記；若有，簡短提醒老師是否先跑一次 `campus-quick-capture`。
3. 盤點本期間內變動的教育筆記：
   - `01專案/*備課教案/`（或 `02領域/備課教案/`）：哪些教案標記了 `needs_revision: true` 或剛完成微復盤？
   - `02領域/班級經營/` 與 `02領域/親師溝通/`：哪些追蹤事項（`followup_status: tracking | waiting_reply`）已到期或待結案？
   - **隱形學生關懷雷達掃描**（導師模式必跑、科任模式僅掃重點關注學生）：找出 `status: active` 且距離 `last` 超過 `care_radar_days` 天的學生名單（最多列前 5 位提醒下週順手打個招呼，**絕不用責備語氣**）。

---

### 步驟 2：生成精煉復盤（防倦怠與減熵規則）

嚴格套用 `Templates/Campus/Teaching-Review Template.md` 骨架，並遵守以下紅線：
1. **3 分鐘讀完（字數上限）**：Weekly 模式全文控制在 **1,000～1,500 中文字**內；同一事件不跨區重複書寫。
2. **收穫心態置頂（Gain Before Gap）**：開場必先列出 **3 件本階段老師做得不錯、或孩子讓人會心一笑的小事**，先回血再檢討。
3. **一事深盤 × 阿德勒課題分離**：每次只挑最耗神或最觸動的 **1 件事** 深盤，清楚拆開「我能調整的教學／界線」與「家長／大環境的非我課題」，主動幫老師卸下不該背的罪惡感。
4. **人機留白（Human-in-the-Loop）**：在 `## 六、✍️ 給老師自己的 2 分鐘直心留白` 中，AI 只提 **1 個溫和且切中要害的照鏡提問**，`- **我的真實想法**：` 與 YAML `rating` 一律留空給老師親填（`status: in-progress`）。

---

### 步驟 3：強制去識別化教育智慧蒸餾（`wiki/` 編譯關卡）

從本階段實戰紀錄中，主動篩選出 **1～2 個具備跨年度複用價值** 的洞見（例如某單元的破題教法、某類同儕衝突的修復步驟、某種親師焦慮的降溫話術）：

1. **先查 `wiki/` 既有條目（增量綜合原則）**：
   - 若 `wiki/教學策略與迷思/`、`wiki/班級經營SOP/` 或 `wiki/學生輔導與親師心法/` 已有同主題條目 → 採**增量更新**（補充新實戰案例與微調），嚴禁無預警覆蓋舊脈絡。
   - 若無 → 依 `Templates/Campus/TeachingWiki Template.md` 建議新建條目。
2. **強制執行 4 項去識別化自我審計（缺一不可）**：
   - [ ] 內文與 YAML 完全不含任何學生真實姓名、小名或座號？
   - [ ] 完全不含任何家長姓名、職業細節或特定家庭可辨識特徵？
   - [ ] 已將具體班級代號（如 `502班`）抽象化為年段描述（如 `國小高年級`）？
   - [ ] YAML 已正確標註 `deidentified: true`、`categories: ["[[Wiki]]"]`、`tags: [wiki, campus/wisdom]` 與 `sources` 溯源？
3. **預覽確認後才寫入 `wiki/`**，並同步註冊回 `wiki/index.md` 與追加操作紀錄至 `wiki/log.md`（100% 遵循 `gavintux/skills` 的 LLM-Wiki 規格）。

---

## 邊界分工提醒

- 本技能聚焦**教育專業與教學班經復盤＋教育智慧蒸餾**；老師的個人生活、健康與全盤日常復盤，繼續搭配使用 `gavintux/skills` 的 `obsidian-review`，兩者輸出檔名各自獨立（`Review-Campus-*` vs. `Review-*`），互不覆蓋。
