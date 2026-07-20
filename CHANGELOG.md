# Changelog

## 2026-07-20

### Added

- 建立 Flask application factory、設定、WSGI 與 Render/Gunicorn 部署檔。
- 新增 14 個 SQLAlchemy models、Alembic 初始 migration 與 seed script。
- 新增登入、角色／案件 ACL、CSRF、錯誤處理與稽核紀錄。
- 新增公開網站、儀表板、案件 CRUD、任務、期限、時間軸、關係人、文件、每日收件、AI 分類、AI 草稿、知識庫與管理頁面。
- 新增檔案白名單、大小限制、安全檔名、SHA-256、非公開儲存與授權下載。
- 新增 responsive design system、共用元件、互動 JavaScript、搜尋、排序、Modal、Dropdown 與 AI 助理。
- 新增 10 項 Pytest 整合測試及 6 份交付文件。
- 收錄使用者提供之 PRD、TDD、Backlog、Master Specification、Design System、驗證報告與 UI 參考圖。

### Changed

- 將提供的儀表板視覺語言轉為可操作、資料庫驅動的 Jinja 介面。
- 將未提供憑證的外部服務集中為明確 Mock/Adapter，不產生假成功狀態。

### Removed

- 無刪除使用者原始檔。ZIP 排除 `.env`、虛擬環境、Git metadata、快取、開發資料庫及上傳內容。
