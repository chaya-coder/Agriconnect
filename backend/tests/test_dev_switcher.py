from conftest import H


DEV = {"X-AgriConnect-Dev": "1"}


def test_switcher_is_off_unless_demo_mode(client, farmer, monkeypatch):
    monkeypatch.delenv("ALLOW_DEV_RESET", raising=False)
    assert client.get("/api/dev/personas").status_code == 404
    assert client.post("/api/dev/login-as", json={"user_id": farmer[0]}, headers=DEV).status_code == 404


def test_switcher_lists_and_logs_in_only_demo_accounts(client, monkeypatch):
    monkeypatch.setenv("ALLOW_DEV_RESET", "1")
    import seed
    seed.run(inplace=False, demo=False)
    d = client.get("/api/dev/personas").json()
    assert d["demo_mode"] and d["password"] == "Demo@1234"
    roles = [p["role"] for p in d["personas"]]
    assert roles == sorted(roles, key=lambda r: {"farmer": 0, "buyer": 1, "company": 2, "admin": 3}[r]) and {"farmer", "buyer", "company", "admin"} <= set(roles)
    admin = next(p for p in d["personas"] if p["role"] == "admin")
    tok = client.post("/api/dev/login-as", json={"user_id": admin["id"]}, headers=DEV).json()["token"]
    assert client.get("/api/me", headers=H(tok)).json()["role"] == "admin"
    from conftest import mk_user
    real_id, _ = mk_user("buyer", name="Real Customer", email="real@example.com", buyer_type="retailer")
    assert client.post("/api/dev/login-as", json={"user_id": real_id}, headers=DEV).status_code == 404   # non-demo accounts can never be impersonated
    assert "real@example.com" not in str(d)


def test_login_as_needs_the_custom_header_so_a_web_page_cannot_trigger_it(client, monkeypatch):
    monkeypatch.setenv("ALLOW_DEV_RESET", "1")
    assert client.post("/api/dev/login-as", json={"user_id": 1}).status_code == 403          # no header (what a cross-site form or no-cors fetch can send)
