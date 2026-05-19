import sys
import os

# 将项目根目录加入 sys.path（基于本文件位置）
_project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _project_root)

import asyncio
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from app.ai_service import generate_code, cache_info, cache_clear
from app.sandbox import execute


# --------------- 路径常量 ---------------

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATIC_DIR = os.path.join(BASE_DIR, "static")
INDEX_PATH = os.path.join(STATIC_DIR, "index.html")


# --------------- Pydantic models ---------------

class GenerateRequest(BaseModel):
    prompt: str
    chart_type: str = "math_3d"


class GenerateResponse(BaseModel):
    success: bool
    figure_json: str | None = None
    error: str | None = None


# --------------- FastAPI app ---------------

app = FastAPI(title="Chat2Chart AI", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------- Exception handlers ---------------

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"success": False, "figure_json": None, "error": str(exc)},
    )


# --------------- Routes ---------------

@app.get("/api/health")
async def health():
    return {"status": "ok"}


@app.get("/api/cache")
async def cache_status():
    """查看代码生成缓存状态（调试用）。"""
    return cache_info()


@app.post("/api/cache/clear")
async def clear_cache():
    """清空代码生成缓存（调试用）。"""
    count = cache_clear()
    return {"cleared": count}


@app.post("/api/generate")
async def generate(req: GenerateRequest):
    try:
        code = generate_code(req.prompt, req.chart_type)
        result = execute(code)
        if result.get("success"):
            return {"success": True, "figure_json": result.get("figure_json"), "error": None}
        else:
            return {"success": False, "figure_json": None, "error": result.get("error", "Unknown error")}
    except Exception as e:
        return {"success": False, "figure_json": None, "error": str(e)}


@app.get("/", response_class=HTMLResponse)
async def index():
    with open(INDEX_PATH, "r", encoding="utf-8") as f:
        return f.read()


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
