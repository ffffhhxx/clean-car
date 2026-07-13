"""
本地服务 —— 设备列表接口（FastAPI 版）
启动：.venv/Scripts/python server.py
文档：http://localhost:8080/docs
"""
import httpx
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Demo API", version="1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_URL = "https://cloud.ly-gps.com"
HEADERS = {
    "Content-Type": "application/json",
    "accessKey": "575871f5a84d4819aea328c4665486d1",
}
TIMEOUT = httpx.Timeout(30.0)


async def _post(path: str, body: dict) -> dict:
    """通用 POST 代理"""
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        resp = await client.post(f"{BASE_URL}{path}", headers=HEADERS, json=body)
    resp.raise_for_status()
    return resp.json()


# ==================== 设备列表 ====================

@app.get("/api/getDeviceList", tags=["设备管理"])
async def get_device_list(
    pageNumber: int = Query(1),
    pageSize: int = Query(33),
    keyword: str = Query(""),
):
    return await _post("/api/basis/getDeviceList", {
        "pageNumber": pageNumber,
        "pageSize": pageSize,
        "keyword": keyword,
    })


@app.post("/api/getDeviceList", tags=["设备管理"])
async def post_device_list(body: dict = {}):
    body.setdefault("pageNumber", 1)
    body.setdefault("pageSize", 33)
    body.setdefault("keyword", "")
    return await _post("/api/basis/getDeviceList", body)


# ==================== 车辆定位 ====================

@app.get("/api/getLocate", tags=["设备管理"])
async def get_locate(
    deviceNoList: str = Query("", description="设备号，逗号分隔，如 14166230441,14166230442"),
):
    devices = [d.strip() for d in deviceNoList.split(",") if d.strip()]
    return await _post("/api/lbs/getLocate", {
        "carNoList": [],
        "deviceNoList": devices,
        "returnCoord": "GCJ-02",
    })


@app.post("/api/getLocate", tags=["设备管理"])
async def post_locate(body: dict = {}):
    body.setdefault("carNoList", [])
    body.setdefault("deviceNoList", [])
    body.setdefault("returnCoord", "BD-09")
    return await _post("/api/lbs/getLocate", body)


# ==================== 轨迹查询 ====================

@app.get("/api/getPlyLocus", tags=["设备管理"])
async def get_ply_locus(
    deviceNo: str = Query(..., description="设备号"),
    startTime: int = Query(..., description="开始时间戳(毫秒)"),
    endTime: int = Query(..., description="结束时间戳(毫秒)"),
):
    return await _post("/api/lbs/getPlyLocus", {
        "startTime": startTime,
        "endTime": endTime,
        "carNo": None,
        "deviceNo": deviceNo,
        "returnCoord": "GCJ-02",
    })


@app.post("/api/getPlyLocus", tags=["设备管理"])
async def post_ply_locus(body: dict = {}):
    body.setdefault("carNo", None)
    body.setdefault("returnCoord", "GCJ-02")
    return await _post("/api/lbs/getPlyLocus", body)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
