"""OTP: every case. The provider is SIMULATED (no SMS, no cost); everything else (hashing, expiry, attempts, single use, supersede,
cooldown, rate limit, roles, suspension, concurrency) is real."""
import concurrent.futures as cf
from datetime import timedelta

import pytest
from sqlalchemy import select, update

from conftest import H, mk_user
from app.db import SessionLocal
from app.models import Otp, User


def ask(client, phone="9876543210"):
    r = client.post("/api/auth/otp/request", json={"phone": phone})
    assert r.status_code == 200, r.text
    return r.json()


def verify(client, code, phone="9876543210", **kw):
    return client.post("/api/auth/otp/verify", json={"phone": phone, "code": code, **kw})


def age(phone, seconds):
    """Move every code of this number `seconds` into the past (skips the resend cooldown / simulates elapsed time)."""
    with SessionLocal() as db:
        db.execute(update(Otp).where(Otp.phone == phone).values(expires_at=Otp.expires_at - timedelta(seconds=seconds)))
        db.commit()


def detail(r):
    return r.json()["detail"]


def test_new_farmer_signs_up_free(client):
    r = ask(client)
    assert r["simulated"] and r["expires_in"] == 300 and r["resend_after"] == 20 and "no SMS" in r["notice"]
    v = verify(client, r["demo_code"], name="Asha", language="kn")
    assert v.status_code == 200
    j = v.json()
    assert j["new"] is True and j["registration_fee"] == 0 and j["user"]["role"] == "farmer" and j["user"]["language"] == "kn" and j["user"]["name"] == "Asha"
    assert client.get("/api/me", headers=H(j["token"])).json()["phone"] == "9876543210"


def test_name_is_optional_and_unknown_language_falls_back(client):
    j = verify(client, ask(client)["demo_code"], language="xx-nonsense").json()
    assert j["user"]["name"] == "Farmer" and j["user"]["language"] == "en"


def test_existing_farmer_signs_in_with_same_account(client):
    j1 = verify(client, ask(client)["demo_code"], name="Asha").json()
    age("9876543210", 60)
    j2 = verify(client, ask(client)["demo_code"], name="Other Name").json()
    assert j2["new"] is False and j2["user"]["id"] == j1["user"]["id"] and j2["user"]["name"] == "Asha"   # no duplicate account, name unchanged


@pytest.mark.parametrize("raw", ["98765 43210", "+91 98765-43210", "09876543210", "919876543210", " 9876543210 "])
def test_phone_formats_resolve_to_the_same_number(client, raw):
    r = client.post("/api/auth/otp/request", json={"phone": raw}).json()
    assert r["phone"] == "9876543210"
    assert verify(client, r["demo_code"], phone=raw).status_code == 200


@pytest.mark.parametrize("bad", ["12345", "5876543210", "98765432", "abcdefghij", "", "98765432101234"])
def test_invalid_phone_is_rejected_with_a_clear_message(client, bad):
    r = client.post("/api/auth/otp/request", json={"phone": bad})
    assert r.status_code == 422 and "valid 10-digit" in r.text


@pytest.mark.parametrize("bad", ["12345", "1234567", "abcdef", ""])
def test_malformed_code_is_rejected(client, bad):
    ask(client)
    assert verify(client, bad).status_code == 422


def test_code_with_spaces_or_dashes_is_accepted(client):
    code = ask(client)["demo_code"]
    assert verify(client, f"{code[:3]} {code[3:]}").status_code == 200


def test_wrong_code_counts_down_then_locks_even_for_the_right_code(client):
    r = ask(client); right = r["demo_code"]; wrong = "000000" if right != "000000" else "111111"
    left = []
    for _ in range(5):
        x = verify(client, wrong)
        assert x.status_code == 400 and detail(x)["code"] == "wrong"
        left.append(detail(x)["attempts_left"])
    assert left == [4, 3, 2, 1, 0]
    locked = verify(client, right)
    assert locked.status_code == 429 and detail(locked)["code"] == "locked" and "new code" in detail(locked)["message"]
    age("9876543210", 60)
    assert verify(client, ask(client)["demo_code"]).status_code == 200             # a fresh code works again


def test_code_cannot_be_used_twice(client):
    code = ask(client)["demo_code"]
    assert verify(client, code).status_code == 200
    again = verify(client, code)
    assert again.status_code == 400 and detail(again)["code"] == "already_used"


def test_expired_code(client):
    code = ask(client)["demo_code"]
    age("9876543210", 301)
    x = verify(client, code)
    assert x.status_code == 400 and detail(x)["code"] == "expired" and "new code" in detail(x)["message"]


def test_verify_without_requesting(client):
    x = verify(client, "123456")
    assert x.status_code == 400 and detail(x)["code"] == "not_requested"


def test_only_the_newest_code_works(client):
    old = ask(client)["demo_code"]
    age("9876543210", 60)
    new = ask(client)["demo_code"]
    while new == old:                      # (6-digit collision, 1 in 900000: draw again so the check is deterministic)
        age("9876543210", 25); new = ask(client)["demo_code"]
    x = verify(client, old)
    assert x.status_code == 400 and detail(x)["code"] == "wrong"               # the superseded code is dead
    assert verify(client, new).status_code == 200


def test_resend_cooldown_and_rate_limit(client):
    ask(client)
    x = client.post("/api/auth/otp/request", json={"phone": "9876543210"})
    assert x.status_code == 429 and detail(x)["code"] == "cooldown" and 0 < detail(x)["retry_after"] <= 20
    for _ in range(4):                                        # 5 codes in total are allowed per 10 minutes
        age("9876543210", 25); ask(client)
    age("9876543210", 25)
    y = client.post("/api/auth/otp/request", json={"phone": "9876543210"})
    assert y.status_code == 429 and detail(y)["code"] == "too_many_requests"


def test_buyer_or_company_number_cannot_use_farmer_otp(client):
    mk_user("buyer", name="B", email="b@x.com", phone="9123456789", buyer_type="retailer")
    r = ask(client, "9123456789")
    x = verify(client, r["demo_code"], phone="9123456789")
    assert x.status_code == 403 and detail(x)["code"] == "wrong_role" and "buyer" in detail(x)["message"].lower()


def test_suspended_farmer_is_blocked(client):
    uid, _ = mk_user("farmer", name="S", phone="9234567890")
    with SessionLocal() as db:
        db.get(User, uid).suspended = True
        db.commit()
    r = ask(client, "9234567890")
    x = verify(client, r["demo_code"], phone="9234567890")
    assert x.status_code == 403 and detail(x)["code"] == "suspended"


def test_concurrent_verifies_create_exactly_one_session_and_one_account(client):
    code = ask(client)["demo_code"]
    with cf.ThreadPoolExecutor(8) as ex:
        codes = list(ex.map(lambda _: verify(client, code).status_code, range(8)))
    assert codes.count(200) == 1 and set(codes) <= {200, 400}
    with SessionLocal() as db:
        assert len(db.execute(select(User).where(User.phone == "9876543210")).scalars().all()) == 1


def test_codes_are_never_stored_in_plain_text(client):
    code = ask(client)["demo_code"]
    with SessionLocal() as db:
        o = db.execute(select(Otp)).scalars().one()
        assert code not in o.code_hash and len(o.code_hash) == 64


def test_production_mode_never_returns_the_code(client, monkeypatch):
    monkeypatch.setenv("OTP_SHOW_CODE", "0")
    r = ask(client)
    assert "demo_code" not in r and r["sent"]


def test_two_different_numbers_do_not_interfere(client):
    a, b = ask(client, "9876543210")["demo_code"], ask(client, "9876543211")["demo_code"]
    if a != b:
        assert verify(client, b, phone="9876543210").status_code == 400         # another number's code never works
    assert verify(client, b, phone="9876543211").status_code == 200
    assert verify(client, a, phone="9876543210").status_code == 200
