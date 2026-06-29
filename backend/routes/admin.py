"""Admin routes: settings, API keys, model catalogue, history export, danger zone."""
import csv
import io

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend import config
from backend.database import crud
from backend.database.models import SessionLocal
from backend.services import ai_router

router = APIRouter(prefix="/admin/api", tags=["admin"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# --- Model catalogue & settings --------------------------------------------

@router.get("/catalog")
def catalog():
    """Static model catalogue for the provider/model dropdown."""
    return config.MODEL_CATALOG


@router.get("/settings")
def get_settings(db: Session = Depends(get_db)):
    crud.ensure_defaults(db)
    settings = crud.get_all_settings(db)
    settings.pop("categories", None)  # categories served separately
    return {
        "settings": settings,
        "categories": crud.get_categories(db),
        "tones": config.TONES,
        "api_key_masks": crud.get_api_key_masks(db),
        "default_system_prompt": config.DEFAULT_SYSTEM_PROMPT,
    }


class SettingsUpdate(BaseModel):
    active_provider: str | None = None
    active_model: str | None = None
    system_prompt: str | None = None
    tone: str | None = None
    max_words: str | None = None
    company_name: str | None = None
    signoff: str | None = None


@router.put("/settings")
def update_settings(payload: SettingsUpdate, db: Session = Depends(get_db)):
    for key, value in payload.model_dump(exclude_none=True).items():
        crud.set_setting(db, key, str(value))
    return {"ok": True}


# --- Categories -------------------------------------------------------------

class CategoryItem(BaseModel):
    name: str
    enabled: bool = True


class CategoriesUpdate(BaseModel):
    categories: list[CategoryItem]


@router.put("/categories")
def update_categories(payload: CategoriesUpdate, db: Session = Depends(get_db)):
    crud.set_categories(db, [c.model_dump() for c in payload.categories])
    return {"ok": True}


# --- API keys ---------------------------------------------------------------

class ApiKeyPayload(BaseModel):
    provider: str
    api_key: str


@router.post("/keys")
def save_key(payload: ApiKeyPayload, db: Session = Depends(get_db)):
    if payload.provider not in config.PROVIDERS:
        raise HTTPException(status_code=400, detail="Unknown provider.")
    if not payload.api_key.strip():
        raise HTTPException(status_code=400, detail="API key cannot be empty.")
    crud.save_api_key(db, payload.provider, payload.api_key.strip())
    return {"ok": True, "mask": crud.get_api_key_masks(db).get(payload.provider)}


@router.delete("/keys/{provider}")
def delete_key(provider: str, db: Session = Depends(get_db)):
    crud.delete_api_key(db, provider)
    return {"ok": True}


class TestPayload(BaseModel):
    provider: str
    model: str
    api_key: str | None = None  # if omitted, use the saved key


@router.post("/test")
async def test_connection(payload: TestPayload, db: Session = Depends(get_db)):
    key = payload.api_key.strip() if payload.api_key else crud.get_api_key(db, payload.provider)
    if not key:
        raise HTTPException(status_code=400, detail="No API key provided or saved.")
    ok, message = await ai_router.test_connection(payload.provider, key, payload.model)
    return {"ok": ok, "message": message}


# --- History export & danger zone -------------------------------------------

@router.get("/history/export")
def export_history(db: Session = Depends(get_db)):
    rows = crud.list_messages(db, limit=100000)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["id", "created_at", "content", "category", "sentiment", "model_used", "reply"])
    for r in rows:
        writer.writerow([
            r.id,
            r.created_at.isoformat() if r.created_at else "",
            r.content,
            r.category,
            r.sentiment,
            r.model_used,
            r.reply,
        ])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=prism_history.csv"},
    )


@router.delete("/history")
def clear_history(db: Session = Depends(get_db)):
    deleted = crud.clear_messages(db)
    return {"ok": True, "deleted": deleted}
