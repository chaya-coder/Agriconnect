from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from . import agent, bidding
from .core import current_user, user_from_token, audit, flush_events, require
from .db import get_db
from .models import AuditLog, Listing, User

router = APIRouter(prefix="/agent")


class ChatIn(BaseModel):
    text: str = Field(min_length=1, max_length=600)
    lang: str = "en"
    context: dict | None = None


class ConfirmIn(BaseModel):
    action_token: str


def optional_user(authorization: str = Header(default=""), db: Session = Depends(get_db)) -> User | None:
    if authorization.lower().startswith("bearer "):
        try:
            return user_from_token(db, authorization[7:])
        except HTTPException:
            return None
    return None


@router.post("/chat")
def chat(body: ChatIn, db: Session = Depends(get_db), user: User | None = Depends(optional_user)):
    out = agent.respond(db, user, body.text, body.lang, body.context)
    # every agent turn is logged (tool + intent, not full personal data)
    audit(db, user.id if user else None, "agent_turn", f"intent:{out['intent']} tool:{out['tool']}", body.text[:200])
    db.commit()
    return out


@router.post("/confirm")
async def confirm(body: ConfirmIn, db: Session = Depends(get_db), user: User = Depends(require("farmer"))):
    """The ONLY way the agent causes a write: the user explicitly confirmed on screen."""
    action = agent.verify_action(user.id, body.action_token)
    if not action:
        raise HTTPException(400, "This confirmation expired or is invalid. Ask me again.")
    if action["type"] != "create_listing":
        raise HTTPException(400, "Unknown action")
    p = action["payload"]
    f = db.get(User, user.id)
    li = Listing(farmer_id=user.id, crop=p["crop"], quantity_kg=p["quantity_kg"], expected_price=p["expected_price"], min_price=p["min_price"],
                 quality=p["quality"], state=f.state, district=f.district, lat=f.lat, lon=f.lon, description="Created with KrishiSathi (confirmed by farmer)")
    db.add(li)
    db.flush()
    bidding.publish_listing(db, li, 60)
    audit(db, user.id, "agent_create_listing", f"listing:{li.id}", "confirmed on screen")
    db.commit()
    await flush_events(db)
    return {"listing_id": li.id}
