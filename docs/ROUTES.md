# 逢甲大學生搭車共乘平台 路由與頁面設計 (ROUTES)

## 1. 路由總覽

| 功能模組 | HTTP 方法 | URL 路徑 | 對應模板 / 響應格式 | 說明 |
| --- | --- | --- | --- | --- |
| **首頁/共乘大廳** | GET | `/` | `rides/index.html` | 顯示所有開放的共乘，支援篩選。 |
| **會員管理** | GET | `/auth/login` | `auth/login.html` | 登入頁面 |
| | POST | `/auth/login` | 重導向至 `/` | 提交登入表單 |
| | GET | `/auth/register` | `auth/register.html` | 註冊頁面 |
| | POST | `/auth/register` | 重導向至 `/auth/login` | 提交註冊表單 |
| | POST | `/auth/logout` | 重導向至 `/auth/login` | 登出當前帳號 |
| | GET | `/auth/profile` | `auth/profile.html` | 個人檔案頁，顯示平均星等與評語。 |
| **行程管理** | GET | `/rides/new` | `rides/create.html` | 新增行程表單（防呆驗證） |
| | POST | `/rides/new` | 重導向至 `/` | 提交新增行程 |
| | GET | `/rides/<id>/edit` | `rides/create.html` | 編輯行程表單 |
| | POST | `/rides/<id>/edit` | 重導向至 `/` | 提交編輯行程 |
| | POST | `/rides/<id>/delete`| 重導向至 `/` | 取消/刪除該行程 |
| | GET | `/rides/<id>` | `rides/detail.html` | 行程詳情，若行程結束則提供評價表單 |
| **智慧匹配** | GET | `/rides/<id>/matches`| `rides/matches.html` | 列出該行程相似匹配的推薦列表 |
| | POST | `/rides/matches/<id>/apply` | 重導向至 `/rides/<id>` | 申請共乘（建立 pending 匹配與發送通知） |
| | POST | `/rides/matches/<id>/accept` | 重導向至 `/` | 接受共乘申請（更新狀態與發送通知） |
| | POST | `/rides/matches/<id>/reject` | 重導向至 `/` | 拒絕共乘申請（更新狀態與發送通知） |
| | POST | `/rides/<id>/complete`| 重導向至 `/rides/<id>` | 司機標記行程為已完成 |
| **通知中心** | GET | `/notifications/poll`| JSON 數據 | API：JavaScript 輪詢未讀通知 |
| | POST | `/notifications/<id>/read`| JSON 數據 | API：標記通知為已讀 |
| **信用評價** | POST | `/ratings/submit` | 重導向至 `/auth/profile` | 提交星等評分與評論 |

---

## 2. 核心路由處理邏輯

### 1. `/rides/new` [POST]
- **輸入參數**：表單欄位 `type` (offer/request), `start_point`, `destination`, `departure_time`, `seats`
- **防呆驗證**：
  - 出發時間必須大於目前系統時間，否則發送 `flash('出發時間不能是過去的時間！', 'danger')` 並重返表單。
  - 空位數/需求人數必須大於 0，否則 `flash('人數或空位必須大於 0！', 'danger')` 並重返表單。
- **後續處理**：呼叫 `Ride.create()` 將資料存入 `rides` 資料表，重導向至大廳。

### 2. `/rides/<id>/matches` [GET]
- **邏輯演算法**：
  1. 根據 ID 查詢該行程。
  2. 若該行程 `type = offer` (司機)，則在 `rides` 表中搜尋：
     - `type = request` (乘客)
     - `start_point` 相同 或 `destination` 相同（精準/模糊比對）
     - `status = 'open'`
     - `departure_time` 在該司機出發時間的前後 2 小時內 (`ABS(julianday(departure_time) - julianday(target_time)) * 24 <= 2`)
     - 發布者非自己。
  3. 若該行程 `type = request` (乘客)，則反向搜尋 `type = offer` 的司機。
  4. 回傳推薦列表供使用者選擇並申請。

### 3. `/notifications/poll` [GET]
- **說明**：這是前端 JS 在後台每 5 秒定時呼叫的端點。
- **輸入**：從 Session 獲取當前登入使用者的 `user_id`。
- **輸出**：
  ```json
  {
    "status": "success",
    "unread_count": 2,
    "notifications": [
      {
        "id": 12,
        "message": "同學 周佳叡 申請加入您的共乘行程（逢甲大學 -> 台中高鐵站）",
        "created_at": "2026-06-16 17:30:10"
      }
    ]
  }
  ```

---

## 3. Jinja2 模板說明

- **`base.html`**：全局骨架。引入 Google Outfit 字型與 CSS，導覽列整合通知鈴鐺（顯示未讀紅點與懸浮通知清單）。底部含有 JS Polling 與動態 Toast 彈窗效果。
- **`auth/login.html` & `auth/register.html`**：採用高質感玻璃擬物風（Glassmorphism）的卡片設計。
- **`rides/index.html`**：共乘大廳。頂部有卡片式統計數據（例如：當前開放行程數、已成功媒合次數），下方有篩選表單，右側或列表內直接提示「智慧匹配」按鈕。
- **`rides/create.html`**：新增/編輯共乘行程，日期欄位在 JS 端設定 `min` 屬性為當下時間，進行初步防呆。
- **`rides/matches.html`**：智慧匹配推薦列表頁。以進度條或相似度卡片展示推薦行程。
- **`rides/detail.html`**：行程細節。顯示地圖風格卡片（非真實地圖，以 CSS 設計出乘車資訊卡的精緻質感），展示司機/乘客資訊。若狀態為 `completed`，顯示 5 星評分卡片供填寫。
- **`auth/profile.html`**：個人檔案。展示大頭貼圖示、基本學號、電話、以及「收到的評價卡片」，並顯示由黃色星標組成的平均星等（如 ⭐⭐⭐⭐☆ 4.5/5）。
