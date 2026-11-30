import os
os.environ["DATABASE_URL"] = "postgresql+psycopg://postgres@localhost:5433/agriconnect_test"
os.environ["OTP_SHOW_CODE"] = "1"
os.environ["PRICENET_WARM"] = "0"        # tests read the simulated code from the API; real deployments leave this unset (fail closed)

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.db import Base, engine, SessionLocal
from app.main import app
from app.models import User
from app.core import hash_password, make_token


@pytest.fixture(autouse=True)
def clean_db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    from app import core as _core
    _core._hits.clear()                      # the in-memory rate limiter must not leak between tests
    yield


@pytest.fixture
def client():
    return TestClient(app)


def H(token):
    return {"Authorization": f"Bearer {token}"}


def mk_user(role, **kw):
    with SessionLocal() as db:
        u = User(role=role, name=kw.pop("name", role), verified=kw.pop("verified", True),
                 phone=kw.pop("phone", None), email=kw.pop("email", None),
                 password_hash=hash_password("password123"), **kw)
        db.add(u)
        db.commit()
        return u.id, make_token(u)


@pytest.fixture
def farmer():
    return mk_user("farmer", name="Ravi", phone="9000000001", state="Karnataka", district="Shivamogga", lat=13.93, lon=75.57)


@pytest.fixture
def buyers():
    return [mk_user("buyer", name=f"Buyer{i}", email=f"b{i}@x.com", buyer_type="wholesaler", lat=12.97 + i, lon=77.59) for i in range(1, 4)]


@pytest.fixture
def admin():
    return mk_user("admin", name="Admin", email="admin@x.com")


def make_listing(client, token, **over):
    body = dict(crop="Tomato", quantity_kg=1000, quality="A", expected_price=2500, min_price=1800, publish=True)
    body.update(over)
    r = client.post("/api/listings", json=body, headers=H(token))
    assert r.status_code == 200, r.text
    return r.json()


def fund(client, token, amount):
    r = client.post("/api/wallet/topup", json={"amount": amount}, headers=H(token))
    iid = r.json()["intent_id"]
    r = client.post(f"/api/wallet/sandbox/pay/{iid}", headers=H(token))
    assert r.status_code == 200, r.text
    return iid
