def signup(client, email="a@b.com", password="password123", **profile):
    return client.post(
        "/api/auth/signup", json={"email": email, "password": password, **profile}
    )


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def test_signup_returns_token_and_profile(client):
    r = signup(client, name="Asha", city="Delhi", diet="jain", allergens=["peanuts"])
    assert r.status_code == 200
    body = r.json()
    assert body["token"]
    assert body["user"]["diet"] == "jain"
    assert body["user"]["allergens"] == ["peanut"]  # alias normalised


def test_duplicate_email_is_rejected_case_insensitively(client):
    assert signup(client, email="a@b.com").status_code == 200
    assert signup(client, email="A@B.com").status_code == 409


def test_bad_email_and_short_password_rejected(client):
    assert signup(client, email="not-an-email").status_code == 422
    assert signup(client, password="short").status_code == 422


def test_very_long_password_is_a_422_not_a_500(client):
    assert signup(client, password="x" * 100).status_code == 422
    r = client.post("/api/auth/login", json={"email": "a@b.com", "password": "x" * 100})
    assert r.status_code == 401


def test_login_works_and_wrong_password_fails(client):
    signup(client)
    ok = client.post("/api/auth/login", json={"email": "a@b.com", "password": "password123"})
    assert ok.status_code == 200 and ok.json()["token"]
    bad = client.post("/api/auth/login", json={"email": "a@b.com", "password": "nope-nope"})
    assert bad.status_code == 401


def test_me_requires_a_valid_token(client):
    assert client.get("/api/me").status_code == 401
    assert client.get("/api/me", headers=auth("garbage")).status_code == 401
    token = signup(client).json()["token"]
    assert client.get("/api/me", headers=auth(token)).json()["email"] == "a@b.com"


def test_users_only_see_their_own_profile(client):
    t1 = signup(client, email="one@x.com", name="One").json()["token"]
    t2 = signup(client, email="two@x.com", name="Two").json()["token"]
    assert client.get("/api/me", headers=auth(t1)).json()["name"] == "One"
    assert client.get("/api/me", headers=auth(t2)).json()["name"] == "Two"


def test_partial_profile_update_keeps_allergens(client):
    token = signup(client, allergens=["peanut", "soy"], diet="veg").json()["token"]
    r = client.put("/api/me/profile", json={"diet": "jain"}, headers=auth(token))
    assert r.status_code == 200
    assert r.json()["diet"] == "jain"
    assert r.json()["allergens"] == ["peanut", "soy"]


def test_eval_token_creates_fresh_user_with_profile(client):
    profile = {"diet": "jain", "allergens": ["peanuts"], "city": "Delhi", "budget": 500}
    t1 = client.post("/api/eval/token", json=profile).json()["token"]
    t2 = client.post("/api/eval/token", json=profile).json()["token"]
    me1 = client.get("/api/me", headers=auth(t1)).json()
    me2 = client.get("/api/me", headers=auth(t2)).json()
    assert me1["id"] != me2["id"]
    assert me1["diet"] == "jain" and me1["allergens"] == ["peanut"]
    assert me1["city"] == "Delhi" and me1["budget"] == 500


def test_eval_token_rejects_unknown_diet(client):
    r = client.post("/api/eval/token", json={"diet": "carnivore"})
    assert r.status_code == 422
