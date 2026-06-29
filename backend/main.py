"""Prism — App entry point. Mounts routers and serves the frontend."""
import uvicorn
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend import config
from backend.database.models import SessionLocal, init_db
from backend.database import crud
from backend.routes import admin, messages

app = FastAPI(title="Prism", description="Every message, refracted into clarity.")


@app.on_event("startup")
def on_startup():
    init_db()
    db = SessionLocal()
    try:
        crud.ensure_defaults(db)
    finally:
        db.close()


# API routers
app.include_router(messages.router)
app.include_router(admin.router)


# --- Frontend pages ---------------------------------------------------------

@app.get("/")
def index():
    return FileResponse(config.FRONTEND_DIR / "index.html")


@app.get("/admin")
def admin_page():
    return FileResponse(config.FRONTEND_DIR / "admin.html")


# Static assets (css/, js/)
app.mount("/", StaticFiles(directory=str(config.FRONTEND_DIR)), name="static")


if __name__ == "__main__":
    uvicorn.run("backend.main:app", host=config.HOST, port=config.PORT, reload=True)
