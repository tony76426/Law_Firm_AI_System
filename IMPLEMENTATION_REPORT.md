# 實作報告

## 完成狀態

本次建立可啟動、可測試、可部署的 Flask 全端專案。所有主要畫面由後端 Route 產生，案件、文件、任務、期限、收件、草稿與稽核均讀寫資料庫；沒有以靜態 UI 圖取代功能。

## 已完成頁面（35 個可導覽視圖）

1. 公開首頁、服務介紹、聯絡、隱私權。
2. 登入、忘記密碼。
3. 儀表板。
4. 案件列表、新增、詳細、編輯、封存確認。
5. 任務追蹤、期限／開庭行程、關係人。
6. 文件列表、文件詳細與人工分類。
7. 每日收件批次列表、批次人工覆核。
8. AI 分類中心、AI 撰狀列表、草稿編輯與核准。
9. 卷證整理、知識庫、團隊協作、報表分析、通知中心。
10. 個人設定、系統設定、使用者與權限、稽核紀錄。
11. 403、404、413、500 狀態頁。

## 已完成功能

- 共用 Layout、深色 Sidebar、Topbar、Breadcrumb、Flash、Dropdown、Modal、AI 助理、響應式介面。
- Session 登入／登出、密碼雜湊、角色限制、案件 ACL 與 CSRF。
- 案件 CRUD（刪除採軟刪除）、搜尋、時間軸、任務、期限與關係人建立。
- 安全文件上傳、白名單、大小限制、安全檔名、SHA-256、非公開儲存、授權下載與軟刪除索引。
- 每日多檔收件、批次、頁碼、來源雜湊、分類建議、案件配對與人工確認。
- AI 分類／草稿 Mock、信心分數、原因、編輯／核准控制；不覆蓋原始資料。
- API：`GET /api/health`、`GET /api/matters`、`POST /api/assistant`；以及 `/healthz`。
- Alembic 初始 migration、SQLite/PostgreSQL 設定、seed、Gunicorn 與 Render Blueprint。

## 資料表

`user`、`matter`、`matter_member`、`contact`、`task`、`deadline`、`timeline`、`document`、`intake_batch`、`intake_page`、`draft`、`knowledge`、`notification`、`audit`。模型含主鍵、外鍵、必要索引、唯一約束、時間戳與適用的軟刪除欄位。

## 第三方服務與 Mock

- 已完成介面：本機 Storage Adapter、AI Adapter、Drive 資料夾 Adapter 與 Email/Calendar/LINE 設定邊界。
- 真實串接：本機受保護檔案儲存與資料庫實際可用。
- Mock：Google Drive、AI Provider、Email、Calendar、LINE。未提供憑證，未捏造金鑰，也不會對外傳送。設定完成後仍須依正式租戶授權策略補上 Provider client 並在 sandbox 驗收。

## 重要決策與假設

- 依 Master Specification，以 Google Drive 為正式原件權威、PostgreSQL 為結構化狀態權威；開發環境採受保護 local storage。
- AI 建議與人工確認欄位分離，避免未核准內容變成正式資料。
- 案件刪除與文件刪除採軟刪除，保留稽核能力。
- UI 僅有一張儀表板參考圖；其他必要頁面依 PRD、Design System、導覽與工作流程補齊。
- 部分管理頁採共用視覺模板，但每個項目有獨立 Route、權限與真實資料來源，並非單一假頁面。

## 與完整正式版規格的差異

MVP 未實作真實 OCR、Embedding/RAG、背景工作佇列、Google OAuth token 交換、跨服務 filing saga、真正 Email/Calendar/LINE 發送、書狀 DOCX 匯出、第二人覆核與完整證據矩陣 CRUD。這些需要正式帳號、供應商選擇、風險規則及使用者驗收；現有 UI 與 Adapter 清楚標為 Mock，沒有宣稱已正式串接。

## 測試結果

Pytest：10/10 通過。Alembic 從空白 SQLite upgrade 成功。詳細證據與未測項目見 `TEST_REPORT.md`。
