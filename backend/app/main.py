import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.encoders import ENCODERS_BY_TYPE
from fastapi.middleware.cors import CORSMiddleware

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
from .routes_dev import router as dev_router
from .routes_pricenet import router as pricenet_router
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
    yield
    task.cancel()


app = FastAPI(title="AgriConnect AI API", version="0.1", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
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
    def dev_reset(mode: str = "minimal"):
        import sys
        from pathlib import Path
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
        import seed
        seed.run(inplace=True, demo=(mode == "demo"))
        return {"reset": True, "mode": mode}


@app.get("/api/health")
def health():
    return {"ok": True}
