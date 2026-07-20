# 理然法律工作臺

以案件為核心的 Flask 全端系統，整合案件、權限、任務、期限、時間軸、受保護文件、每日批次收件、AI 分類人工覆核、可編輯草稿、知識庫與稽核紀錄。介面依提供的深色側欄、白色高密度工作區、青綠狀態色與金色品牌元素實作。

## 已交付能力

- 公開首頁、服務、聯絡、隱私權、登入與忘記密碼。
- Session 登入、Werkzeug 密碼雜湊、角色與案件 ACL、CSRF、錯誤頁面。
- 案件建立／讀取／搜尋／編輯／軟刪除，並串接時間軸。
- 任務狀態、期限行事曆、關係人、團隊、通知、報表、設定與稽核入口。
- 文件格式及大小驗證、安全檔名、非公開儲存、SHA-256、授權下載、AI 建議與人工確認。
- 每日收件批次、原始頁順序與雜湊、案件與分類人工確認。
- AI 撰狀 Mock、草稿編輯與律師核准狀態；無憑證仍可完整演示工作閉環。
- SQLite 開發、PostgreSQL 正式環境、Alembic migration、Render Blueprint、Gunicorn 與健康檢查。

## 系統架構

瀏覽器由 Flask/Jinja2 產生回應；Route 先執行登入、角色與案件 ACL，再透過 SQLAlchemy 存取 SQLite/PostgreSQL。原始文件在開發環境存放於 `instance/uploads`，只可經授權 Route 下載。`app/services/adapters.py` 集中封裝 Storage、Google Drive、AI、Email、Calendar 與 LINE 的開發 fallback。

原始檔的正式權威來源規劃為 Google Drive；PostgreSQL 負責案件、權限、索引、狀態、版本與稽核。AI 結果一律先存為建議，不直接覆寫正式分類或法律結論。

## Windows 本機安裝

```bat
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
flask --app app.py db upgrade
python app.py
```

開啟 `http://127.0.0.1:5000`。預設 `AUTO_INIT_DB=true` 會在全新開發資料庫建立結構並載入示範資料；若要嚴格只使用 migration，可設為 `false`，先執行 `flask --app app.py db upgrade`，再執行 `python scripts/seed.py`。

macOS/Linux：

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
flask --app app.py db upgrade
python app.py
```

## 測試帳號

| 角色 | 帳號 | 密碼 |
|---|---|---|
| 管理員／合夥律師 | `admin@liran.law` | `LiranDemo2026!` |
| 承辦律師 | `lawyer@liran.law` | `LiranDemo2026!` |
| 法務助理 | `assistant@liran.law` | `LiranDemo2026!` |

這些僅為本機 seed 帳號。正式上線前必須停用或更換，不得沿用示範密碼。

## 測試與健康檢查

```bash
python -m pytest -q
flask --app app.py routes
curl http://127.0.0.1:5000/healthz
```

測試涵蓋公開頁、登入／登出、保護頁面、主要模組、案件 CRUD、搜尋、文件上傳／下載／分類／軟刪除、收件覆核、角色 ACL、任務、API、檔案拒絕與 404。實測結果見 `TEST_REPORT.md`。

## 環境變數

完整清單見 `.env.example`。至少必須設定：

- `SECRET_KEY`：正式環境的高熵隨機字串。
- `DATABASE_URL`：SQLite 或 Render PostgreSQL 連線字串；程式會相容修正舊式 `postgres://`。
- `AUTO_INIT_DB`：開發可為 `true`；正式建議 `false` 並以 migration 控制。
- `SESSION_COOKIE_SECURE`：HTTPS 正式環境設為 `true`。
- `MAX_UPLOAD_MB`、`UPLOAD_FOLDER`：上傳限制及非公開位置。
- `AI_PROVIDER`、`DRIVE_PROVIDER`、`EMAIL_PROVIDER`：無憑證時設為 `mock`。

請用 `python -c "import secrets; print(secrets.token_urlsafe(48))"` 產生 `SECRET_KEY`。不要提交 `.env`、OAuth 憑證或 Token。

## 資料庫與 Migration

```bash
flask --app app.py db upgrade
flask --app app.py db current
python scripts/seed.py
```

正式資料庫需在部署前執行 `db upgrade`。備份、還原、保留期間與 migration rollback 必須由正式維運人員核定。

## Render 部署

1. 將專案推送至私人 Git 儲存庫，Render 選擇 Blueprint 並讀取 `render.yaml`。
2. 建立 Web Service 與 PostgreSQL；確認 `DATABASE_URL` 已由資料庫注入。
3. 於 Render Secret 設定正式第三方憑證，保持 `AUTO_INIT_DB=false`、`SESSION_COOKIE_SECURE=true`。
4. Build Command：`pip install -r requirements.txt && flask --app app.py db upgrade`。
5. Start Command：`gunicorn --bind 0.0.0.0:$PORT --workers 2 --threads 4 wsgi:app`。
6. Health Check：`/healthz`。部署後測試登入、ACL、上下載與 404。

初次正式建置請以 Render Shell 執行 `flask --app app.py create-admin`，依安全提示輸入電子郵件、姓名與至少 12 字元密碼；production 不會自動載入展示帳號。

注意：Render Web Service 本機磁碟可能是短暫的。正式文件必須改接 Google Drive/GCS 等持久儲存後才可上線。

## 第三方服務

- Google Drive：建立 Google Cloud 專案、啟用 Drive API、建立 OAuth Client 或 Workspace 服務帳號，將資料夾授權給該身分，再填入 `GOOGLE_*` 變數。正式 Adapter 尚需依組織授權策略完成 token 交換；在此之前 `DRIVE_PROVIDER=mock`。
- AI：申請供應商金鑰後填入 `OPENAI_API_KEY` 與 `AI_MODEL`，再實作／啟用 provider client。現有 `AIAdapter` 提供可重現的 Mock 分類與草稿，UI 明確標示人工覆核。
- Email：驗證正式寄件網域並填入 SMTP 變數；目前忘記密碼不寄信且明確標示 Mock。
- Google Calendar、LINE：建立 OAuth／Channel、核定 Redirect URI 與 Webhook，再設定 `.env.example` 所列變數。目前沒有對外傳送。

## 常見錯誤

- `no such table`：確認執行 `flask --app app.py db upgrade`，或開發環境設 `AUTO_INIT_DB=true`。
- PostgreSQL 驅動錯誤：重新執行 `pip install -r requirements.txt`，確認 URL 使用 `postgresql://`。
- 413：檔案超過 `MAX_UPLOAD_MB`。
- 403：帳號角色或案件成員權限不足；不要以直接修改 URL 規避。
- 上傳後檔案消失：正式環境若仍用 local storage，需切換持久磁碟或 Drive Adapter。
- 無法登入：確認 seed 已執行；正式環境不得期待展示帳號存在。

## 安全與限制

本交付提供基礎安全控制，但不是滲透測試或法律意見。正式上線前仍須完成 OAuth、外部服務真實 sandbox 測試、機密管理、資料保留政策、備份還原演練、資安測試、條款審閱與實機驗收，詳見 `MANUAL_FOLLOWUP.md`。
