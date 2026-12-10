# Campus — 國小教師 Obsidian AI 協作與第二大腦系統

> 一套專為**國小老師（導師／科任通用）**打造的 **Obsidian + AI Agent Skills** 教育工作流套件，基於 [`gavintux/skills`](https://github.com/gavintux/skills)（PARA + `AboutMe` 風格憲法 + LLM-Wiki + Obsidian Bases）延伸設計。
>
> 幫助老師輕鬆**備課與跨年增修教材**、下課 30 秒**隨手記下學生與班級狀況**、在復盤中將經驗**去識別化沉澱為一輩子的教育智慧**，更透過長期累積的師生與親師脈絡，給予每個孩子精準而有溫度的引導，**讓學生更認識自己、發展自己**。

**快速導覽**：[核心理念與飛輪](#核心理念與教育智慧飛輪) · [新手 5 步驟無痛開箱](#新手-5-步驟無痛開箱指南) · [既有使用者升級指南](#既有使用者升級與版本更新指南-upgrading) · [收錄 7 個 Campus Skills](#收錄-7-個-campus-skills-與-gavintuxskills-分工) · [導師 vs. 科任雙模式](#透過-teacherprofile-一鍵切換導師與科任模式) · [5 張教師儀表板 Bases](#5-張開箱即用教師-obsidian-bases-儀表板) · [學生個資與教育倫理紅線](#學生個資與教育倫理紅線必讀) · [倉庫結構](#倉庫結構-repository-layout)

---

## 核心理念與教育智慧飛輪

1. **一句話多點分流（解課間 10 分鐘痛點）**：下課口述 30 秒同時提到學生亮點、班級氣氛、教案卡關與家長訊息，`campus-quick-capture` 透過學生名冊校正同音錯字並一次拆條分流到對應檔案。
2. **優勢視角 × 縱貫成長畫像（不只記違規，更記孩子如何發光）**：拒絕把學生資料變成「問題記點簿」，用跨學期累積的具體小事產出「**給孩子的自我覺察對話引導卡**」、親師會談懶人包與去罐頭味期末評語。
3. **對內實名留痕 × 對外與 `wiki/` 強制去識別化**：學生與親師原始脈絡安全留存本機；復盤提煉進 `wiki/` 的教學策略、班經 SOP 與輔導心法一律剝離個人身分，累積成可長期分享與迭代的教育智慧庫。
4. **跨年複用、越教越輕鬆**：每次授課後的 1 分鐘微復盤自動留存在教案底部，明年備課前 AI 直接調出去年卡關點與學生迷思，快速升級教材。

---

## 新手 5 步驟無痛開箱指南

### 步驟 1：準備基礎環境與搭配安裝 `gavintux/skills`
1. 安裝 **[Obsidian](https://obsidian.md/)** 並建立你的教師知識庫資料夾（例如 `~/Obsidian/CampusVault`），開啟核心外掛 **Bases**、**模板（Templates）**、**反向連結（Backlinks）** 與 **每日筆記（Daily Notes）**。
2. 以支援 [Agent Skills](https://agentskills.io/) 的 AI 工具（如 Antigravity、Claude Code、Gemini CLI、Cursor）開啟該 Vault 資料夾，並確認本機具備 **Python 3.9+** 與 **Node.js 18+**。
3. **搭配安裝通用技能（推薦）**：本專案與 [`gavintux/skills`](https://github.com/gavintux/skills) 共享同一套 PARA、YAML 屬性與 `AboutMe` 風格憲法，建議先安裝通用技能（用於匯入課綱 PDF／Word 教案、擴充學科名詞卡與維護個人寫作風格憲法）：
   ```bash
   npx skills add gavintux/skills
   ```

---

### 步驟 2：安裝本倉庫的 7 個 Campus Skills
在你的 Vault 目錄下安裝 `campus` 的 7 個教師專屬 Skills（可依你的 GitHub 倉庫位址或本機路徑安裝）：
```bash
# 從本倉庫安裝全部 7 個 Campus Skills
npx skills add gavintux/campus
```
> 若是在本機測試，亦可直接將本倉庫 `skills/campus-*` 複製至 Vault 的 `.agents/skills/` 目錄。

---

### 步驟 3：一鍵初始化標準 PARA × Karpathy LLM-Wiki × Campus 架構
將以下 Prompt 完整貼給 AI Agent，一次建立符合 **[Karpathy LLM-Wiki](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f)** 理念、標準 **PARA** 與 **國小教師隱私分層** 的完整 Vault 骨架（若原本已依 `gavintux/skills` 初始化過 Vault，本步驟只會安全增量補齊，絕不覆蓋舊資料）：

```text
實作符合 Karpathy LLM-Wiki (https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f) 理念的國小教師第二大腦系統，並適配標準 PARA 的 Obsidian Vault 目錄架構。

請依照以下 4 個步驟逐步引導我完成初始化（已存在之目錄與個人筆記一律保留不覆蓋）：

【步驟 1：建立完整 PARA × Campus Vault 目錄結構】
檢查並建立以下目錄（僅補齊缺失部分）：
- 00inbox/
- 00inbox/campus/
- 00inbox/cards/
- 00inbox/_archive/campus/
- 01專案/DailySummaries/
- 01專案/115-1_備課教案/
- 01專案/115-1_班級活動/
- 02領域/AboutMe/Context/
- 02領域/AboutMe/Judgment/
- 02領域/班級經營/
- 02領域/學生檔案/
- 02領域/親師溝通/
- 02領域/人脈名片/
- 03資料/raw/
- 03資料/Clippings/
- 03資料/課綱與教材/
- 03資料/研習與文獻/
- 04檔案/
- wiki/教學策略與迷思/
- wiki/班級經營SOP/
- wiki/學生輔導與親師心法/
- wiki/概念/
- wiki/綜合/
- Daily/
- Notes/
- Templates/Campus/
- Templates/Bases/
- Attachment/cards/

【步驟 2：建立核心規格檔 agent.md 與範本】
1. 將 templates/Campus/ 與 templates/Bases/ 複製至 Vault 的 Templates/ 對應資料夾（不覆蓋既有同名檔）。
2. 建立 Vault 根目錄 agent.md：
   - 若根目錄尚無 agent.md：直接複製 templates/Campus/agent.md（完整包含 LLM-Wiki 10%–25% 濃縮注入、增量綜合、Notes/ 衝突避讓、YAML 溯源、index/log 同步與四級學生個資去識別化紅線）。
   - 若根目錄已存在舊版 agent.md：將 templates/Campus/agent-campus-snippet.md 增量附加於文末。

【步驟 3：初始化 LLM-Wiki 中樞檔案與教師個人檔案】
1. 若尚無 wiki/index.md，從 templates/Campus/wiki-index-template.md 建立（填入今日日期）；若尚無 wiki/log.md，從 templates/Campus/wiki-log-template.md 建立。
2. 若尚未建立 02領域/AboutMe/Context/我的教師檔案.md 與 02領域/AboutMe/Judgment/我的教育理念與帶班原則.md，請從 Templates/Campus/ 對應範本建立，並問我 3 個問題（導師或科任、實名或座號代號模式、本學期任教班級與學校願景）幫我填好初始設定。

【步驟 4：LLM-Wiki 知識注入（Ingest）實戰示範】
完成初始化後，模擬示範一次「將 03資料/研習與文獻/ 或 03資料/Clippings/ 內的一篇教育研習筆記」依 agent.md 規範提煉為去識別化條目（10%–25% 濃縮、YAML 溯源、`[[雙向連結]]`），並展示如何同步註冊回 wiki/index.md 與記錄於 wiki/log.md。
```

> **LLM-Wiki 教師日常三動作**（由 [`agent.md`](./templates/Campus/agent.md) 規範，亦可搭配安裝 `wiki-manager` Skill 強化巡檢）：
> - **Ingest（注入）**：把研習講義、教育專書筆記或網頁剪藏丟進 `03資料/研習與文獻/` 或 `03資料/Clippings/`（唯讀原檔），對 Agent 說「`幫我把這篇研習筆記注入 wiki`」，自動提煉 10%–25% 濃縮條目並同步更新 `wiki/index.md` 與 `wiki/log.md`。
> - **Query（查智與反寫）**：備課或輔導遇卡關時，對 Agent 說「`從 wiki 查我之前整理過的分數迷思或親師降溫策略`」；若產生跨案例新架構，可反寫為 `wiki/綜合/` 新頁。
> - **Lint（健康巡檢）**：期末或每月執行「`巡檢 wiki`」，自動檢查斷鏈、孤島條目、過期觀點與是否全數符合 `deidentified: true` 去識別化紅線。

---

### 步驟 4：設定你的 `TeacherProfile` 與風格憲法
1. 開啟 `02領域/AboutMe/Context/我的教師檔案.md`，確認：
   - `role_mode`: `homeroom`（國小導師）／`subject`（國小科任）／`hybrid`（導師兼科任）
   - `privacy_mode`: `real_name`（本機實名）／`code_name`（座號代號，如 `502-01`）
   - `care_radar_days`: 預設導師 `14` 天、科任 `30` 天
2. 若尚未建立共用的個人寫作基準，對 Agent 說：`幫我初始化個人寫作基準`（呼叫 `write-in-my-voice`），之後你的親師回覆、班級週報與期末評語都會自動套用你自己的真實語氣。

---

### 步驟 5：用內附匿名 Demo 5 分鐘體驗完整飛輪！
本倉庫 [`examples/`](./examples/) 附帶了 3 位虛擬國小學生名冊（[`demo-roster.csv`](./examples/demo-roster.csv)）、範例教案（[`sample-lesson.md`](./examples/sample-lesson.md)）與課間語音隨記（[`sample-capture.md`](./examples/sample-capture.md)），你可以立刻試試這四句指令：
1. `批次匯入學生名冊 examples/demo-roster.csv`（體驗 10 秒建好全班縱貫檔案＋自動防重）
2. `整理課間隨記`（體驗語音同音校準：`王曉明 → 王小明`，一段話同時分流至學生、教案與親師）
3. `幫我回這則家長訊息：老師不好意思，小明這幾天寫作業都拖到九點半，不知道他在學校狀況如何？`（體驗情緒降溫＋3 種自然語氣草稿）
4. `產出學生引導卡 王小明`（體驗把日常紀錄轉化為給孩子看見自己亮點的對話引導卡）

---

## 收錄 7 個 Campus Skills 與 `gavintux/skills` 分工

### Campus 教師專屬 Skills（本倉庫）

| Skill | 職責定位 | 常用觸發指令 |
| :--- | :--- | :--- |
| **[`campus-quick-capture`](./skills/campus-quick-capture/SKILL.md)** | 課間 30 秒隨記彙整與**多點分流**（含學生名冊同音校準與安全封存） | `整理課間隨記`、`記一下剛才上課` |
| **[`campus-lesson-prep`](./skills/campus-lesson-prep/SKILL.md)** | 國小智慧備課、108 課綱正式教案與**跨領域校訂（彈性學習）課程規劃**（內建國小 11 科＋19 議題零幻覺課綱索引與選用《課程手冊》深度摘錄）、跨學期教材增修與科任多班進度表 | `備課 五上分數除法`、`寫正式教案`、`編寫校訂課程`、`增修教案` |
| **[`campus-curriculum-plan`](./skills/campus-curriculum-plan/SKILL.md)** | **學校年度總體課程計畫管理**：匯入既有計畫 CSV、依 108 總綱表 4 檢核 1–6 年級法定節數與校訂缺漏、滾動升版至下學年度，並匯出**送審彙整包（MD＋CSV）**與**校網公告頁（獨立 HTML）** | `匯入課程計畫`、`檢核領域節數`、`升版下年度課程計畫`、`匯出課程計畫送審` |
| **[`campus-student-log`](./skills/campus-student-log/SKILL.md)** | 開學名冊 CSV 批次建檔、優勢視角觀察與師生晤談追加、科任→導師課堂回報 | `批次匯入學生名冊`、`記錄學生觀察`、`整理給導師的回報` |
| **[`campus-parent-comm`](./skills/campus-parent-comm/SKILL.md)** | 親師溝通副駕駛（情緒降溫＋多語氣去官腔草稿）、班級週報與家校追蹤留痕 | `幫我回這則家長訊息`、`寫本週班級週報` |
| **[`campus-student-insight`](./skills/campus-student-insight/SKILL.md)** | 學生縱貫成長畫像、**給孩子的自我覺察對話引導卡**、親師會談懶人包、去罐頭期末評語 | `分析學生 王小明`、`產出學生引導卡`、`寫期末評語` |
| **[`campus-teaching-review`](./skills/campus-teaching-review/SKILL.md)** | 週／段考／學期末復盤（防教師倦怠課題分離＋關懷雷達）與**去識別化 `wiki/` 智慧蒸餾** | `教學週復盤`、`段考復盤`、`學期末復盤` |

### 推薦搭配的 `gavintux/skills` 通用技能（不重造輪子）

| `gavintux/skills` 技能 | 在校園日常中的搭配用途 |
| :--- | :--- |
| **`vault-file-importer`** | 將出版商 Word／PDF／PPTX 教案、課綱、研習講義與段考分析表無痛轉存至 `03資料/` |
| **`obsidian-wikilink-expander`** | 備課時自動將教案裡的學科核心名詞與教學法 `[[雙向連結]]` 擴充成原子筆記 |
| **`obsidian-import-card`** | 掃描並管理研習講師、特教巡迴輔導員、心理師、家長會委員與校外志工名片 |
| **`write-in-my-voice`** | 維護共用的《我的寫作風格憲法》，將你親手改順的親師信／評語定稿回寫演化風格 |
| **`obsidian-daily-review` / `obsidian-review`** | 管理一般非課務的個人閱讀靈感與全生活日／週／月復盤 |

---

## 透過 `TeacherProfile` 一鍵切換導師與科任模式

只要修改 `02領域/AboutMe/Context/我的教師檔案.md` 中的 `role_mode`，所有 Skills 自動調整行為：

| 維度 | 導師模式（`homeroom`） | 科任模式（`subject`） |
| :--- | :--- | :--- |
| **學生建檔** | 開學用 CSV 一次建好全班 20–30 位縱貫主檔 | 以班級主檔為主，僅對「重點關注／特出亮點學生」點狀建檔（免維護 250 檔） |
| **備課教案** | 融合本班學習風格與扶助需求設計三層鷹架 | 強化「**各班授課進度表**」與「首班試教後給下一班的 30 秒微調小抄」 |
| **親師與校內協作** | 直接經營親師對話、聯絡簿與班級週報 | 內建「**科任 → 導師課堂觀察回報草稿**」，聯繫家長前自動提醒知會導師 |
| **關懷雷達** | 預設 14 天掃描全班，揪出久未互動的安靜學生 | 預設 30 天僅掃描已建檔之重點關注學生 |

---

## 5 張開箱即用教師 Obsidian Bases 儀表板

複製 [`templates/Bases/`](./templates/Bases/) 至 Vault 的 `Templates/Bases/` 後即可開啟或嵌入任何筆記：

| 儀表板檔案 | 核心用途與亮點 |
| :--- | :--- |
| **[`Students_Care_Radar.base`](./templates/Bases/Students_Care_Radar.base)** | **隱形學生關懷雷達**：自動計算「距離上次個別互動已過幾天」，避免安靜乖巧的孩子在忙碌學期中被忽略；另附班級分組、重點關注與優勢卡片牆視圖。 |
| **[`Lessons_Iteration.base`](./templates/Bases/Lessons_Iteration.base)** | **教案與教材迭代總覽**：依科目檢視成熟度（`🌱 → 🌞 → 🌲`），一鍵篩選「待增修教案清單（`needs_revision == true`）」。 |
| **[`ParentComms_Followup.base`](./templates/Bases/ParentComms_Followup.base)** | **親師溝通追蹤板**：集中列出「待回覆」與「家校共識追蹤中」事件並依追蹤日期排序，絕不漏接家長約定。 |
| **[`Classes_Overview.base`](./templates/Bases/Classes_Overview.base)** | **任教班級總覽**：檢視本學期所有任教班級、身分、科目、各班導師與最近更新日期。 |
| **[`Teaching_Wiki.base`](./templates/Bases/Teaching_Wiki.base)** | **個人教育智慧庫**：依「教學策略與迷思／班級經營 SOP／學生輔導與親師心法」分類檢視，並附「待補去識別化檢查」防呆視圖。 |

---

## 學生個資與教育倫理紅線（必讀）

> [!CAUTION]
> 學生觀察、輔導脈絡與家長聯絡資料屬於**兒少敏感個資**，請務必遵守以下四條保護原則：
> 1. **本機優先，絕不誤推公開網站或公開 Git**：本倉庫的 [`.gitignore`](./.gitignore) 已預設忽略 `02領域/學生檔案/`、`02領域/親師溝通/`、`02領域/班級經營/` 與 `00inbox/campus/`；若使用 Obsidian Digital Garden 等公開發佈外掛，請僅發佈已去識別化的 `wiki/`。
> 2. **善用座號代號模式（`privacy_mode: code_name`）**：若希望進一步降低實名暴露風險，可將 `TeacherProfile` 設為 `code_name`，系統會以 `502-01.md` 建檔且不寫入學生與家長真名。
> 3. **高敏三級輔導資料不進雲端 AI**：涉及特教鑑定細節、家暴、性平、自傷等兒少保護敏感個案，請於本機檔案僅記載「客觀行為日期與校內輔導室轉介狀態」，詳細訪談紀錄保留於校內法定保密系統。
> 4. **寫入 `wiki/` 強制去識別化**：`campus-teaching-review` 在將經驗蒸餾進 `wiki/` 前，一律強制剝離學生姓名、家長姓名、座號與具體班級代號，僅保留可遷移的教育專業智慧。

---

## 既有使用者升級與版本更新指南 (Upgrading)

當 `campus` 發佈新版本（例如新增 Skill、補齊 108 課綱索引、強化課程計畫工具或新增範本）時，請先檢視 [`CHANGELOG.md`](./CHANGELOG.md) 的異動摘要，再依以下 **4 步驟安全更新**，確保老師的學生檔案、親師脈絡、年度課程計畫與自訂範本完整保留：

> [!TIP]
> **程式層與筆記資料層完全分離**：Skills 與內建 108 課綱索引安裝於 `.agents/skills/`，與你的 Obsidian 筆記（`00inbox/`、`01專案/`、`02領域/`、`03資料/`、`04檔案/`、`wiki/`、`Daily/`、`Notes/`）完全獨立；所有腳本對新版本追加的 YAML 屬性皆採**向下相容設計**（舊檔缺新欄位會自動使用預設值，不會報錯）。

### 1. 更新前安全備份（約 30 秒）
- 確認 Obsidian Sync 或私人雲端硬碟已完成同步，或將整個 Vault 壓縮備份一份至安全位置（含學生實名資料之 Vault **嚴禁**推送至公開 Git 倉庫）。

### 2. 更新既有 Skills 並補裝新加入的 Skills
擇一方式執行即可：

- **方式 A｜請 AI Agent 協助更新（最推薦）**：
  在你的 Vault 工作區對 Agent 輸入：
  ```text
  幫我將 gavintux/campus（與 gavintux/skills）的所有 skills 更新到最新版，並補裝新版新增的 skills；更新過程請絕對不要覆蓋我的筆記、Templates 與 agent.md。
  ```
- **方式 B｜終端機 `npx skills` 指令**：
  ```bash
  # 1. 更新所有「原本已安裝」的 Skills 至最新版本
  npx skills update

  # 2. 補裝倉庫「新加入」的 Skill（例如新版新增的 campus-curriculum-plan）
  npx skills add gavintux/campus
  ```
  > 注意：`npx skills update` 只會更新原本已安裝的 Skills；若 [`CHANGELOG.md`](./CHANGELOG.md) 標註有 `🆕 新增 Skill`，務必再執行一次 `npx skills add gavintux/campus` 補裝。

### 3. 安全增量補齊新範本、Bases 與 LLM-Wiki 骨架（絕不覆蓋舊檔）
- **增量補齊新範本與 Bases**：在終端機加上 `-n`（no-clobber，略過同名既有檔，保留你修改過的範本）：
  ```bash
  cp -rn /path/to/campus/templates/. "/path/to/CampusVault/Templates/"
  ```
- **補齊缺少的目錄或 LLM-Wiki 中樞檔**：若舊版 Vault 尚未建立 `wiki/index.md`、`wiki/log.md` 或新目錄，可請 Agent 依本文件「步驟 3」僅補齊缺少項目（已存在檔案保留不覆蓋）。
- **客製化防衝突建議**：請將個人與校本規則寫在 Vault 根目錄 `agent.md` 與 `02領域/AboutMe/`，避免直接修改 `.agents/skills/campus-*/SKILL.md`，日後每次升級皆可無痛覆蓋更新。

### 4. 升級後 30 秒唯讀快檢（不動任何筆記）
執行不改動檔案的唯讀指令，確認新版腳本與 108 課綱索引已生效：
```bash
python3 .agents/skills/campus-lesson-prep/scripts/lookup_curriculum.py --list-subjects
python3 .agents/skills/campus-curriculum-plan/scripts/curriculum_plan_tool.py --help
python3 .agents/skills/campus-student-log/scripts/find_student.py --vault "." --query ""
```

---

## 倉庫結構 (Repository Layout)

```text
├── CHANGELOG.md                              # 版本演進紀錄與升級異動清單
├── LICENSE
├── README.md
├── .gitignore                                # 含學生與親師實名目錄防呆忽略規則
├── examples/                                 # 5 分鐘開箱體驗匿名範例
│   ├── demo-roster.csv                       # 3 位虛擬國小學生名冊（CSV 批次匯入範本）
│   ├── demo-curriculum-plan.csv              # 國小 1–6 年級年度課程計畫匯入範例（含部定節數與校訂課程）
│   ├── sample-lesson.md                      # 五上數學分數除法範例教案
│   └── sample-capture.md                     # 課間多點分流隨記範例（含語音同音測試）
├── skills/
│   ├── campus-curriculum-plan/               # 學校年度課程計畫匯入、108 總綱節數檢核、升版與送審／公告匯出
│   ├── campus-quick-capture/                 # 課間隨記彙整與多點分流（含掃描與封存腳本）
│   ├── campus-lesson-prep/                   # 國小備課、跨學期教材增修與課後微復盤（內建 108 課綱精煉庫與查詢腳本）
│   ├── campus-student-log/                   # CSV 名冊批次建檔、優勢觀察與科任回報（含匯入／搜尋腳本）
│   ├── campus-parent-comm/                   # 親師溝通副駕駛、班級週報與追蹤留痕
│   ├── campus-student-insight/               # 學生縱貫畫像、自我覺察引導卡與去罐頭評語
│   └── campus-teaching-review/               # 週／段考／期末復盤與去識別化 wiki 智慧蒸餾
└── templates/
    ├── Campus/                               # 16 份教師與 LLM-Wiki 範本（含完整版 agent.md、wiki index/log、108 課綱教案與校訂課程計畫）
    └── Bases/                                # 5 張開箱即用教師 Obsidian Bases 儀表板
```

---

## 授權條款 (License)

本專案採用 [MIT License](./LICENSE) 釋出，歡迎所有教育夥伴自由使用、調整與分享。

---

## 📮 聯絡與贊助 (Support)

如果您喜歡這套 Campus 國小教師 Obsidian Skills，歡迎透過以下方式聯繫作者或給予支持：

* **作者**: Linkc
* **個人網站**: [Linkc Portal](https://gavintux.github.io/yi/)
* **Blog**: [Linkc's Blog](https://2blog.ilc.edu.tw/linkc/)

<a href="https://www.buymeacoffee.com/gavintux" target="_blank"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me A Coffee" style="height: 60px !important;width: 217px !important;" ></a>
