"""Signing in with Google, and the shelf that follows a reader around."""

import time
from types import SimpleNamespace

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from app.accounts import Accounts, Google
from app.brain import DemoBrain
from app.budget import Budget
from app.clubs import Clubs
from app.main import create_app

KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
OURS = "ours.apps.googleusercontent.com"
SHELF = {"name": "Maya", "books": [{"title": "Crime and Punishment", "pages": []}]}


def token(key=KEY, algorithm="RS256", **changes):
    now = int(time.time())
    claims = {"iss": "https://accounts.google.com", "aud": OURS, "sub": "1", "iat": now, "exp": now + 600, "email": "maya@example.com"}
    claims.update(changes)
    return jwt.encode({k: v for k, v in claims.items() if v is not None}, key, algorithm=algorithm)


@pytest.fixture
def accounts(tmp_path):
    return Accounts(tmp_path / "accounts.db")


@pytest.fixture
def app(accounts):
    google = Google(OURS, SimpleNamespace(get_signing_key_from_jwt=lambda _: SimpleNamespace(key=KEY.public_key())))
    return create_app(DemoBrain(), Clubs(":memory:"), Budget(), google=google, accounts=accounts)


def device(app, **who):
    client = TestClient(app, base_url="https://betaal.example")
    reply = client.post("/api/account", json={"credential": token(**who)})
    assert reply.status_code == 200, reply.text
    return client, reply.json()


def test_a_shelf_follows_its_reader_to_another_device(app):
    phone, new = device(app)
    assert new["shelf"] is None and new["rev"] == 0
    assert phone.put("/api/account", json={"who": new["who"], "rev": 0, "shelf": SHELF}).json() == {"rev": 1}
    _, laptop = device(app)
    assert laptop == {"who": new["who"], "shelf": SHELF, "rev": 1}
    assert device(app, sub="2")[1]["shelf"] is None


def test_the_second_device_to_save_is_handed_the_first_ones_shelf(app):
    (phone, new), (laptop, _) = device(app), device(app)
    assert phone.put("/api/account", json={"who": new["who"], "rev": 0, "shelf": SHELF}).status_code == 200
    late = laptop.put("/api/account", json={"who": new["who"], "rev": 0, "shelf": {"books": []}})
    assert late.status_code == 409 and late.json()["shelf"] == SHELF and late.json()["rev"] == 1
    assert laptop.put("/api/account", json={"who": new["who"], "rev": 1, "shelf": SHELF}).json() == {"rev": 2}


@pytest.mark.parametrize(
    "changes",
    [{"aud": "someone-elses-app"}, {"iss": "https://evil.example"}, {"exp": int(time.time()) - 600}, {"sub": None}, {"exp": None}],
)
def test_only_googles_word_for_this_app_is_taken(app, changes):
    reply = TestClient(app).post("/api/account", json={"credential": token(**changes)})
    assert reply.status_code == 401 and "set-cookie" not in reply.headers


def test_forged_sign_ins_are_refused(app):
    forged = token(key=rsa.generate_private_key(public_exponent=65537, key_size=2048))
    unsigned = token(key="", algorithm="none")
    for credential in (forged, unsigned, "not a token at all, just words"):
        assert TestClient(app).post("/api/account", json={"credential": credential}).status_code == 401


def test_one_reader_can_never_save_over_another(app):
    phone, maya = device(app)
    phone.put("/api/account", json={"who": maya["who"], "rev": 0, "shelf": SHELF})
    other, _ = device(app, sub="2")
    assert other.put("/api/account", json={"who": maya["who"], "rev": 1, "shelf": {}}).status_code == 401
    assert phone.get("/api/account").json()["shelf"] == SHELF


def test_nothing_google_knows_is_kept(app, accounts, tmp_path):
    phone, maya = device(app)
    cookie = phone.cookies["betaal_device"]
    accounts._db.commit()
    kept = (tmp_path / "accounts.db").read_bytes()
    assert b"maya@example.com" not in kept and cookie.encode() not in kept and maya["who"].encode() in kept


def test_the_cookie_is_out_of_reach_of_scripts_and_other_sites(app):
    cookie = TestClient(app, base_url="https://betaal.example").post("/api/account", json={"credential": token()}).headers["set-cookie"].lower()
    assert "httponly" in cookie and "secure" in cookie and "samesite=lax" in cookie


def test_signing_out_and_being_forgotten(app):
    (phone, new), (laptop, _) = device(app), device(app)
    phone.put("/api/account", json={"who": new["who"], "rev": 0, "shelf": SHELF})
    phone.post("/api/account/out")
    assert phone.get("/api/account").status_code == 401 and laptop.get("/api/account").json()["shelf"] == SHELF
    assert laptop.delete("/api/account").status_code == 200 and laptop.get("/api/account").status_code == 401
    assert device(app)[1]["shelf"] is None


def test_a_shelf_has_a_size_limit(app):
    phone, new = device(app)
    assert phone.put("/api/account", json={"who": new["who"], "rev": 0, "shelf": {"books": ["x" * 5_100_000]}}).status_code == 413


def test_without_an_id_sign_in_is_not_offered(monkeypatch):
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "")
    client = TestClient(create_app(DemoBrain(), Clubs(":memory:"), Budget()))
    assert client.get("/api/hello").json()["google"] == ""
    assert "google" not in client.get("/").headers["content-security-policy"].replace("fonts.googleapis", "")
    assert client.post("/api/account", json={"credential": token()}).status_code == 404
