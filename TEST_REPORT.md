# 測試報告

測試日期：2026-07-20

## 自動化測試

執行：`python -m pytest -q`

結果：**10 passed，0 failed**（3.51 秒）。SQLAlchemy 測試期間出現 2 個 `Query.get()` 相容性警告，來源是 Flask-SQLAlchemy 的 `get_or_404` 內部路徑，不影響結果。

| 測試範圍 | 結果 |
|---|---|
| 首頁、服務、隱私權、Health | 通過 |
| 未登入保護與導向登入 | 通過 |
| 正確／錯誤登入、登出 | 通過 |
| 12 個主要登入後模組渲染 | 通過 |
| 案件新增、讀取、搜尋、編輯、軟刪除 | 通過 |
| 文件上傳、授權下載、人工分類、軟刪除 | 通過 |
| 每日收件、多頁保存、人工歸案 | 通過 |
| 助理案件 ACL 與管理員動作限制 | 通過 |
| 任務、案件 API、AI 助理 API、404 | 通過 |
| 禁止副檔名拒絕 | 通過 |

## Migration 與啟動驗證

- `flask db migrate` 成功產生 14 個資料表的初始 migration。
- 使用全新 SQLite 執行 `flask db upgrade` 成功。
- Python compile 與 Flask application import 成功。
- Gunicorn／健康檢查在封裝前另以本機程序驗證；啟動指令與 Render 設定一致。

## 修正紀錄

1. 首次測試因測試執行器未將專案根目錄放入 import path 而中止；新增 `pytest.ini` 的 `pythonpath = .` 後重跑，10 項全通過。
2. 初次 migration 初始化遇到預先存在的空 `migrations/versions` 目錄；清除空目錄後由 Flask-Migrate 正式初始化，生成與 upgrade 成功。

## 尚未能完整自動測試

- Google Drive、Email、Google Calendar、LINE、正式 AI：未提供帳號及憑證，僅能測 Adapter 的開發 fallback。
- PostgreSQL 實體服務：本環境未提供正式 PostgreSQL；SQLAlchemy URI 與 `psycopg` 驅動已配置，需在 Render staging 做 migration 與併發驗收。
- 真實瀏覽器矩陣、手機實機、WCAG 稽核、視覺回歸與滲透測試：須人工／專用環境執行。
- 法律內容正確性及正式分類準確率：必須使用去識別真實資料，由律師建立 ground truth 驗收。
