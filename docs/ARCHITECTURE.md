# 逢甲大學生搭車共乘平台 系統架構設計 (ARCHITECTURE)

## 1. 技術架構說明

本專案採用傳統但成熟且輕量的 **Flask MVC** 架構：
- **後端 (Controller)**：使用 Python + Flask。利用 Blueprint 將路由模組化，分成 `auth`、`rides`、`notifications` 與 `ratings` 等模組。
- **資料庫 (Model)**：使用 SQLite 與 Python 原生 `sqlite3` 套件。資料表間建立適當的外鍵（Foreign Key）關聯。每次連線結束時透過 context manager 或生命週期鉤子確保正確 `close()`，以解決 SQLite Database Locked 錯誤。
- **模板引擎 (View)**：使用 Jinja2，負責動態渲染 HTML 頁面。搭配原生 CSS（玻璃擬物與暗黑風格美化），配合 JavaScript Fetch API 處理非同步資料傳輸。

---

## 2. 專案資料夾結構

```text
ke100-feng-chia/
├── app/
│   ├── __init__.py          # Flask 應用程式初始化與資料庫初始化註冊
│   ├── models/              # 資料庫操作邏輯 (Model)
│   │   ├── __init__.py
│   │   ├── user.py          # 使用者資料表操作
│   │   ├── ride.py          # 行程資料表操作
│   │   ├── match.py         # 共乘匹配/申請資料表操作
│   │   ├── notification.py  # 系統通知資料表操作
│   │   └── rating.py        # 評價與星等資料表操作
│   ├── routes/              # 路由與控制器邏輯 (Controller)
│   │   ├── __init__.py
│   │   ├── auth.py          # 註冊、登入、個人檔案路由
│   │   ├── rides.py         # 行程發布、編輯、智慧匹配路由
│   │   ├── notifications.py # 通知中心 API（供輪詢）
│   │   └── ratings.py       # 提交評價路由
│   └── templates/           # HTML 模板 (View)
│       ├── base.html        # 基礎版型（包含 CSS 樣式、Lucide 圖標與 Notification 輪詢）
│       ├── auth/
│       │   ├── login.html
│       │   ├── register.html
│       │   └── profile.html
│       └── rides/
│           ├── index.html   # 共乘大廳
│           ├── create.html  # 發布/修改行程
│           ├── matches.html # 智慧推薦匹配列表
│           └── detail.html  # 行程詳情（含評論表單）
├── database/
│   └── schema.sql           # SQLite 建表語法
├── instance/
│   └── database.db          # SQLite 本地資料庫檔 (執行 run.py 後產生)
├── docs/
│   ├── PRD.md
│   ├── ARCHITECTURE.md
│   ├── FLOWCHART.md
│   ├── DB_DESIGN.md
│   └── ROUTES.md
├── app.py                   # 應用程式入口
├── run.py                   # 啟動與自動資料初始化腳本
├── requirements.txt         # 套件依賴
└── .gitignore
```

---

## 3. 元件關係與資料流向

### 系統元件互動圖
```mermaid
flowchart TD
    Browser[瀏覽器] <-->|HTTP Requests / fetch| Flask[Flask 路由]
    Flask <-->|呼叫 CRUD 方法| Models[Python Models]
    Models <-->|SQL 查詢與關閉| SQLite[(SQLite 資料庫)]
    Flask -->|填入變數| Jinja2[Jinja2 模板]
    Jinja2 -->|回傳渲染後的 HTML| Browser
```

### 通知中心 Polling 資料流
1. 瀏覽器（`base.html` 中的 JS）每 5 秒透過 `fetch()` 發送非同步 GET 請求至 `/notifications/poll`。
2. Flask 路由接收請求，調用 `Notification.get_unread_by_user()`。
3. 取得未讀通知後，Flask 以 JSON 格式回傳給瀏覽器。
4. 瀏覽器端 JS 解析 JSON，並動態將新通知渲染至 UI 側欄，且透過 Toast 提示使用者，無須手動重整頁面。

---

## 4. 關鍵設計決策

1. **輕量資料庫選擇**：選擇 SQLite。它是單一檔案資料庫，極適合本地開發與學術專案。為避免 SQLite 被多執行緒寫入鎖定，後端實作 Model 時，每次資料庫讀寫都將使用 `with sqlite3.connect(...) as conn:` 的寫法，在 block 結束後自動釋放/關閉資源。
2. **通知 Polling 代替 WebSocket**：WebSocket 的建置與伺服器維護成本高。針對此專案的需求，利用 5 秒一次的 `setInterval` 進行 JavaScript Fetch 輪詢即可達到即時通知效果，且程式碼簡潔易懂。
3. **無前端框架的互動處理**：不引入 React/Vue，使用 Jinja2 渲染主要頁面以求速度；在即時通知或彈出評價這類需要局部刷新的操作，則以原生 JS `fetch()` 呼叫 Flask JSON API，並操作 DOM 進行局部渲染。
