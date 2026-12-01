import asyncio
import os
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.encoders import ENCODERS_BY_TYPE
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DataError, DBAPIError

from .db import Base, engine, SessionLocal
from . import models  # noqa: F401
from .routes_core import router as core_router
from .routes_wallet import router as wallet_router
from .routes_store import router as store_router
from .routes_admin import router as admin_router
from .routes_market import router as market_router
from .routes_upload import router as upload_router, UPLOAD_DIR
from fastapi.staticfiles import StaticFiles
from .routes_agent import router as agent_router
from .core import hub, flush_events
from .routes_analytics import router as analytics_router
from .routes_tts import router as tts_router
from .routes_dev import router as dev_router, dev_action
from .routes_pricenet import router as pricenet_router, warm
from .routes_trust import router as trust_router
from .routes_pool import router as pool_router
from . import transactions


def _sweep():
    db = SessionLocal()
    try:
        transactions.run_expiry(db)
        db.commit()
        flush_events(db)
    finally:
        db.close()


async def expiry_loop():
    while True:
        try:
            await asyncio.to_thread(_sweep)   # never block the event loop with DB work
        except Exception as e:  # keep sweeping after errors
            print("expiry error", e)
        await asyncio.sleep(15)


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)
    hub.loop = asyncio.get_running_loop()
    task = asyncio.create_task(expiry_loop())
    if os.getenv("PRICENET_WARM", "1") == "1":
        asyncio.get_running_loop().run_in_executor(None, warm)               # background pre-computation
    yield
    task.cancel()


app = FastAPI(title="AgriConnect AI API", version="0.1", lifespan=lifespan)

MAX_BODY = 2_000_000            # bytes; uploads (3 MB image) are allowed a larger body on their own path
SECURITY_HEADERS = {"X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY", "Referrer-Policy": "no-referrer",
                    "Permissions-Policy": "geolocation=(self), microphone=(self), camera=()", "Cross-Origin-Resource-Policy": "cross-origin"}


@app.middleware("http")
async def harden(request, call_next):
    limit = 3_500_000 if request.url.path.endswith("/uploads") else MAX_BODY
    cl = request.headers.get("content-length")
    if cl and cl.isdigit() and int(cl) > limit:
        return JSONResponse({"detail": "Request body too large"}, status_code=413)
    resp = await call_next(request)
    for k, v in SECURITY_HEADERS.items():
        resp.headers.setdefault(k, v)
    if request.url.path.startswith("/uploads/"):
        resp.headers["Content-Security-Policy"] = "default-src 'none'; sandbox"      # an uploaded file can never run as a page
    return resp


@app.exception_handler(DBAPIError)
async def db_input_error(request, exc: DBAPIError):
    """Values that pass validation but cannot be stored (overflow, bad encoding) are a client error, not a server crash."""
    if isinstance(exc, (DataError,)):
        return JSONResponse({"detail": "A value is out of the allowed range"}, status_code=422)
    raise exc
_ORIGINS = ["http://localhost:3000", "http://127.0.0.1:3000"] + [o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()]      # extra origins (e.g. the Vercel site) are opt-in via env
app.add_middleware(CORSMiddleware, allow_origins=_ORIGINS,
                   allow_methods=["*"], allow_headers=["*"], allow_credentials=True)
app.include_router(core_router, prefix="/api")
app.include_router(wallet_router, prefix="/api")
app.include_router(store_router, prefix="/api")
app.include_router(admin_router, prefix="/api")
app.include_router(market_router, prefix="/api")
app.include_router(upload_router, prefix="/api")
app.include_router(dev_router, prefix="/api")
app.include_router(tts_router, prefix="/api")
app.include_router(analytics_router, prefix="/api")
app.include_router(agent_router, prefix="/api")
app.include_router(pricenet_router, prefix="/api")
app.include_router(trust_router, prefix="/api")
app.include_router(pool_router, prefix="/api")
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")


import os as _os
if _os.getenv("ALLOW_DEV_RESET") == "1":  # never enabled in production; used by one-command demo reset and E2E tests
    @app.post("/api/dev/reset")
    def dev_reset(mode: str = "minimal", _=Depends(dev_action)):
        import sys
        from pathlib import Path
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
        import seed
        seed.run(inplace=True, demo=(mode == "demo"))
        import threading
        threading.Thread(target=warm, daemon=True).start()
        return {"reset": True, "mode": mode}


@app.get("/api/health")
def health():
    return {"ok": True}
