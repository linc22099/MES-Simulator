from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import psycopg2

from mes_track_in import track_in, track_out, conn_paramas # 從我寫的MES_TRACK_IN匯入track_in函式

#  建立 FastAPI 應用程式實例
app = FastAPI(title="MES 產線管理系統模擬器")

#  定義前端傳資料進來的格式規格（資料守門員）
class TrackInRequest(BaseModel):
    lot_id: str
    machine_id: str

class TrackOutRequest(BaseModel):
    lot_id: str
    next_step: int
    
@app.get("/")
def home():
    return {"message": "MES系統已啟動，請前往/docs進行操作"}

#  及時看板:查看所有批號狀態
@app.get("/lots")
def get_all_lots():
    with psycopg2.connect(**conn_paramas) as  conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT lot_id, current_step, lot_status, machine_id
                    FROM lots
                    ORDER BY lot_id;
                        """)
            rows = cur.fetchall()
#  將取回的list[tuple]轉換成前端能看懂的json字典
    lots_list= []
    for row in rows:
        lots_list.append(
            {
                "lot_id": row[0],
                "current_step": row[1],
                "status": row[2],
                "machine_id": row[3]
            }
        )
    return {"total": len(lots_list), "data": lots_list}

#  開啟一個叫做「進站 (Track-In)」的 API 窗口
@app.post("/track-in")
def api_track_in(req: TrackInRequest):
    # 呼叫你原本寫好的 PostgreSQL 進站函式
    success = track_in(req.lot_id, req.machine_id)
    
    if not success:
        # 如果資料庫防呆攔截（狀態不符或機台故障），回傳 400 錯誤給前端
        raise HTTPException(status_code=400, detail="進站失敗：批號狀態不符或機台故障中")
    
    return {"status": "success", "message": f"批號 {req.lot_id} 已成功進入 {req.machine_id}"}

@app.post("/track-out")
def api_track_out(req: TrackOutRequest):
    # 呼叫你原本寫好的 PostgreSQL 出站函式
    success = track_out(req.lot_id, req.next_step)

    if not success:
        # 如果資料庫防呆攔截（狀態不符或機台故障），回傳 400 錯誤給前端
        raise HTTPException(status_code=400, detail="出站失敗：批號目前非加工中或資料異常")

    return {"status": "success", "message": f"批號 {req.lot_id} 已完成出站 推進至第 {req.next_step}站"}