"""Message analysis routes: POST /analyze, GET /analyze/stream, GET /history."""
import asyncio
import json

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.database import crud
from backend.database.models import SessionLocal
from backend.services import ai_router, prompt_builder
from backend.utils import response_parser

router = APIRouter(tags=["messages"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class AnalyzeRequest(BaseModel):
    message: str


def _serialize(msg) -> dict:
    return {
        "id": msg.id,
        "content": msg.content,
        "category": msg.category,
        "sentiment": msg.sentiment,
        "reply": msg.reply,
        "model_used": msg.model_used,
        "created_at": msg.created_at.isoformat() if msg.created_at else None,
    }


@router.post("/analyze")
async def analyze(req: AnalyzeRequest, db: Session = Depends(get_db)):
    """Run a full (non-streaming) analysis and persist the result."""
    message = (req.message or "").strip()
    if not message:
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    prompt = prompt_builder.build_full_prompt(db, message)
    try:
        raw, model = await ai_router.complete(db, prompt)
    except ai_router.RouterError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"AI provider error: {exc}")

    result = response_parser.parse(raw)
    msg = crud.create_message(
        db,
        content=message,
        category=result["category"],
        sentiment=result["sentiment"],
        reply=result["reply"],
        model_used=model,
    )
    return _serialize(msg)


@router.get("/analyze/stream")
async def analyze_stream(message: str = Query(...), db: Session = Depends(get_db)):
    """SSE endpoint. Emits a `meta` event (category+sentiment), then streams
    the reply character by character as `token` events, then a `done` event."""
    message = (message or "").strip()
    if not message:
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    async def event_gen():
        prompt = prompt_builder.build_full_prompt(db, message)
        try:
            raw, model = await ai_router.complete(db, prompt)
        except ai_router.RouterError as exc:
            yield _sse("error", {"detail": str(exc)})
            return
        except Exception as exc:  # noqa: BLE001
            yield _sse("error", {"detail": f"AI provider error: {exc}"})
            return

        result = response_parser.parse(raw)

        # 1. Send category + sentiment immediately.
        yield _sse("meta", {
            "category": result["category"],
            "sentiment": result["sentiment"],
            "model_used": model,
        })

        # 2. Stream the reply character by character.
        reply = result["reply"]
        for ch in reply:
            yield _sse("token", {"ch": ch})
            await asyncio.sleep(0.008)

        # 3. Persist and signal completion.
        msg = crud.create_message(
            db,
            content=message,
            category=result["category"],
            sentiment=result["sentiment"],
            reply=reply,
            model_used=model,
        )
        yield _sse("done", _serialize(msg))

    return StreamingResponse(
        event_gen(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


def _sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


@router.get("/history")
def history(
    search: str | None = None,
    category: str | None = None,
    sentiment: str | None = None,
    db: Session = Depends(get_db),
):
    rows = crud.list_messages(db, search=search, category=category, sentiment=sentiment)
    return [_serialize(r) for r in rows]
