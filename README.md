# MES 產線管理系統模擬器 (Manufacturing Execution System API)

基於 **FastAPI** 與 **PostgreSQL** 開發的製造執行系統（MES）後端核心模擬專案，實作產線在製品（WIP）進站（Track-In）、出站（Track-Out）、機台狀態防呆控管與完整生產履歷（Lot History）追蹤。

---

## 系統架構 (System Architecture)

採用標準 **三層式架構（Three-Tier Architecture)** 與**關注點分離（Separation of Concerns）** 設計：
```
[ Client / Swagger UI (/docs) ]
               │  HTTP / JSON (RESTful API)
               ▼
[ API Gateway: FastAPI + Uvicorn (main.py) ]
               │  Pydantic 資料驗證 & 狀態碼控管
               ▼
[ Core Business Logic: Python (mes_track_in.py) ]
               │  psycopg2 交易控制 (Transaction)
               ▼
[ Data Layer: PostgreSQL Database ]
    ├── lots         (在製品批號主表)
    ├── machines     (機台狀態主表)
    ├── steps        (製程站點定義表)
    └── lot_history  (生產履歷黑盒子)
```
## 資料庫設計 (Database Schema)

**lots（在製品批號主表）**
```
lot_id       (VARCHAR, PK)  ：批號唯一識別碼（如 lot-01）
current_step (INTEGER)      ：目前所在製程站點代號（如 10、20、30）
qty          (INTEGER)      ：批號生產數量
machine_id   (VARCHAR)      ：目前佔用機台編號（未進站為 NULL）
in_time      (TIMESTAMP)    ：進站或狀態更新時間戳記
lot_status   (VARCHAR)      ：批號狀態（WAIT 待料中 / RUN 加工中 / DONE 完工）
```

**achines（機台主表）**
```
machine_id   (VARCHAR, PK)  ：機台唯一識別碼（如 M-01）
machine_name (VARCHAR)      ：機台名稱（如 1號射出機、一號鍍膜機）
status       (VARCHAR)      ：機台狀態（IDLE 閒置 / RUN 運轉中 / DOWN 故障停機）
```

**steps（製程站點表）**
```
step_id      (INTEGER, PK)  ：站點代號（如 10、20）
step_name    (VARCHAR)      ：站點名稱（如 成型站、度膜站）
```

**lot_history（生產履歷黑盒子)**
```
history_id   (SERIAL, PK)   ：履歷流水號
lot_id       (VARCHAR)      ：異動批號
step_id      (INTEGER)      ：異動當下所在站點
machine_id   (VARCHAR)      ：作業機台編號
action       (VARCHAR)      ：動作類型（TRACK_IN / TRACK_OUT）
action_time  (TIMESTAMP)    ：動作發生時間
```

## 核心工程亮點與防呆機制

**併發搶單防呆（Atomic Update)**
  * 不採用容易產生競態條件（Race Condition）的「先 SELECT 檢查再 UPDATE」寫法，而是透過單條複合條件 SQL（WHERE lot_id = %s AND UPPER(lot_status) = 'WAIT'）搭配 cur.rowcount == 0 原子性攔截異常操作，
  確保同一時間不會發生重複進站或指派給故障（DOWN）／忙碌（RUN）機台。

**交易一致性（ACID Transaction)**
  * 透過 with conn: 管理資料庫交易，確保「更新批號狀態」、「更新機台狀態」與「寫入 lot_history 履歷」三個步驟同進同出（全部成功才 COMMIT，任一環節失敗即自動 ROLLBACK），杜絕幽靈帳務。
    
**API 邊界驗證與狀態碼規範**
  * 使用 Pydantic (BaseModel) 進行輸入型別強制檢查；當業務邏輯防呆觸發時，透過 HTTPException(status_code=400) 回傳明確錯誤原因，區分系統異常（500）與產線操作違規（400）。

## API 端點規格 (API Endpoints)
* GET /
  功能：確認伺服器運作狀態
  
* GET /lots
  功能：查詢所有在製品批號與當前狀態
  
* POST /track-in
  功能：執行批號進站，鎖定機台並記錄履歷
  
  Request Body：**{"lot_id": "lot-01", "machine_id": "M-01"}**
* POST /track-out
  功能：執行批號出站，釋放機台並推進至下一站
  
  Request Body：{"lot_id": "lot-01", "next_step": 20}

## 專案目錄結構 (Project Structure)
```
MES-Simulator/
├── main.py            # FastAPI 路由入口、Pydantic 資料驗證與 HTTP 狀態回應
├── mes_track_in.py    # 核心 MES 業務邏輯 (track_in, track_out) 與 PostgreSQL 交易控制
└── README.md          # 系統架構與工程說明文件
```
## 本機啟動方式 (Quick Start)
* **安裝相依套件**
  pip install fastapi uvicorn psycopg2 pydantic
* **設定資料庫連線**
  確認本機 PostgreSQL 已建立對應資料表（lots、machines、steps、lot_history），並於 mes_track_in.py 中配置 conn_paramas 連線參數。
* **啟動 Uvicorn 伺服器**
  uvicorn main:app --reload
* **進入 Swagger UI 互動測試面板**
  開啟瀏覽器前往：http://127.0.0.1:8000/docs 即可直接透過網頁介面測試各 API 端點。
## 未來擴充規劃 (Roadmap)
  動態製程路線（Routing Table）：引入 routes 資料表取代手動傳入 next_step，讓系統依據產品型號自動判定下一站與完工狀態（DONE）。
  自動化派工（Auto-Dispatching）：實作機台閒置自動配對邏輯（查詢 WHERE status = 'IDLE'），模擬無人化工廠自動進站流程。
