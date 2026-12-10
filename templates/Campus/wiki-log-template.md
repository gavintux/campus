---
categories:
  - "[[Wiki]]"
type:
  - "[[Log]]"
created: {{date}}
updated: {{date}}
deidentified: true
description: "Campus × LLM-Wiki 知識演化變更日誌（依時間序記錄每次 INGEST / DISTILL / SYNTHESIS / LINT 操作）"
tags:
  - wiki
  - log
---

# 📜 LLM-Wiki 知識演化日誌（Change Log）

> 每次 Agent 在 `wiki/` 執行知識注入（`INGEST`）、復盤蒸餾（`DISTILL`）、綜合反寫（`SYNTHESIS`）或品質巡檢（`LINT`）時，皆須於下方依時間序追加一筆紀錄，確保知識演化完全可溯源。

## 操作類型代碼
- `INIT`：初始化知識庫骨架
- `INGEST`：從 `03資料/`（研習講義、文獻、網頁剪藏）提煉注入 `wiki/`
- `DISTILL`：從 `campus-teaching-review` 復盤去識別化蒸餾教育智慧至 `wiki/`
- `SYNTHESIS`：從跨條目問答反寫高階綜合條目至 `wiki/綜合/`
- `LINT`：定期巡檢斷鏈、孤島條目、矛盾觀點與去識別化合規性

---

## 變更紀錄

### {{date}} | INIT
- **來源**：Campus × LLM-Wiki 初始化
- **異動條目**：建立 `[[wiki/index]]` 與 `[[wiki/log]]` 初始骨架，啟用四級權限與去識別化規範。
