import os
from datetime import datetime, time
from zoneinfo import ZoneInfo

import httpx
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse

app = FastAPI(title="Cevaplayıcı 2.0 API", version="2.0.0")

MODEL_NAME = os.getenv("MODEL_NAME", "qwen")
TIMEZONE = os.getenv("TIMEZONE", "Europe/Istanbul")
SCHEDULE_ENABLED = os.getenv("SCHEDULE_ENABLED", "true").lower() in {"1", "true", "yes", "on"}
TIMEOUT = float(os.getenv("REQUEST_TIMEOUT_SECONDS", "90"))


def is_service_time() -> bool:
    if not SCHEDULE_ENABLED:
        return True
    now = datetime.now(ZoneInfo(TIMEZONE)).time()
    return now >= time(10, 0)  # 10:00–23:59; midnight starts the closed period.


def configured_servers():
    servers = [
        ("primary", os.getenv("GPU_PRIMARY_URL", "").strip(), os.getenv("GPU_PRIMARY_API_KEY", "").strip()),
        ("backup", os.getenv("GPU_BACKUP_URL", "").strip(), os.getenv("GPU_BACKUP_API_KEY", "").strip()),
    ]
    return [(name, url, key) for name, url, key in servers if url]


def check_client_key(authorization: str | None):
    expected = os.getenv("APP_API_KEY", "").strip()
    if not expected:
        return
    supplied = (authorization or "").removeprefix("Bearer ").strip()
    if supplied != expected:
        raise HTTPException(status_code=401, detail="Geçersiz veya eksik API anahtarı.")


@app.get("/")
async def root():
    return {"service": "Cevaplayıcı 2.0", "status": "ok", "docs": "/docs"}


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "service": "Cevaplayıcı 2.0",
        "schedule_enabled": SCHEDULE_ENABLED,
        "service_window": "10:00-00:00",
        "timezone": TIMEZONE,
        "primary_configured": bool(os.getenv("GPU_PRIMARY_URL", "").strip()),
        "backup_configured": bool(os.getenv("GPU_BACKUP_URL", "").strip()),
    }


@app.post("/v1/chat/completions")
async def chat(request: Request, authorization: str | None = Header(default=None)):
    check_client_key(authorization)

    if not is_service_time():
        raise HTTPException(status_code=503, detail="Cevaplayıcı şu anda zamanlama dışında. Türkiye saatiyle 10:00–00:00 arasında tekrar dene.")

    servers = configured_servers()
    if not servers:
        raise HTTPException(status_code=503, detail="GPU sunucusu henüz bağlanmadı. GPU_PRIMARY_URL veya GPU_BACKUP_URL ayarlanmalı.")

    try:
        payload = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Geçerli bir JSON gövdesi gönder.")

    if not isinstance(payload, dict) or not isinstance(payload.get("messages"), list):
        raise HTTPException(status_code=400, detail="'messages' dizisi gerekli.")

    payload["model"] = MODEL_NAME
    failures = []

    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        for name, url, api_key in servers:
            headers = {"Content-Type": "application/json"}
            if api_key:
                headers["Authorization"] = f"Bearer {api_key}"
            try:
                response = await client.post(url, json=payload, headers=headers)
                response.raise_for_status()
                return JSONResponse(
                    content=response.json(),
                    status_code=response.status_code,
                    headers={"X-Cevaplayici-GPU": name},
                )
            except (httpx.HTTPError, ValueError) as exc:
                failures.append(f"{name}: {type(exc).__name__}")

    raise HTTPException(
        status_code=502,
        detail={"message": "Birincil ve yedek GPU sunucularına ulaşılamadı.", "failures": failures},
    )
