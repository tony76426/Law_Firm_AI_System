# 專案結構

```text
complete_website_project/
├─ app.py                     # Windows/本機啟動入口
├─ wsgi.py                    # Gunicorn WSGI 入口
├─ config.py                  # 環境變數、資料庫、Cookie、上傳設定
├─ requirements.txt           # Python 依賴
├─ render.yaml                # Render Web + PostgreSQL Blueprint
├─ Procfile                   # 備用部署啟動指令
├─ runtime.txt                # Python 版本
├─ .env.example               # 不含真實秘密的設定範本
├─ app/
│  ├─ __init__.py             # Application factory、擴充套件、seed、錯誤處理
│  ├─ models.py               # 14 個 SQLAlchemy 資料模型
│  ├─ routes.py               # 公開頁、Auth、CRUD、文件、收件、AI、API
│  ├─ services/adapters.py    # Storage、Drive、AI、整合服務 Adapter/Fallback
│  ├─ templates/              # Jinja 共用 Layout 與功能模板
│  │  ├─ base.html            # Header、Sidebar、Flash、Dropdown、AI Modal
│  │  ├─ public.html          # 首頁／服務／聯絡／隱私權
│  │  ├─ dashboard.html       # 儀表板
│  │  ├─ module.html          # 一致元件下的獨立模組頁面
│  │  ├─ auth/                # 登入與忘記密碼
│  │  ├─ matters/             # 案件列表、表單、詳細
│  │  ├─ documents/           # 文件列表與人工覆核
│  │  ├─ intake/              # 批次收件與三段式覆核工作區
│  │  └─ errors/              # 403/404/413/500
│  └─ static/
│     ├─ css/app.css          # Design tokens、桌面/平板/手機響應式樣式
│     └─ js/app.js            # Modal、Dropdown、篩選、排序、AI 助理、快捷鍵
├─ migrations/                # Alembic 設定與初始 schema migration
├─ scripts/seed.py            # 建立開發 seed 資料
├─ tests/                     # Pytest fixture 與整合測試
├─ docs/reference/            # 使用者提供之 PRD/TDD/設計系統與 UI 參考
├─ instance/uploads/          # 非公開本機檔案位置（內容不納入版本控制）
├─ README.md                  # 安裝、測試、部署與整合說明
├─ IMPLEMENTATION_REPORT.md   # 完成功能、資料表、決策、差異
├─ TEST_REPORT.md             # 實際測試結果
├─ MANUAL_FOLLOWUP.md         # 必須人工完成的上線清單
└─ CHANGELOG.md               # 本次新增與修改摘要
```

上傳檔案與 `.env` 不會進入 ZIP；使用者提供的規格文件與 UI 圖則保留在 `docs/reference` 供追溯。
