from datetime import timedelta

import pytest

from app.commerce import service
from app.config import settings


def add(client, h, dish_id, qty=1, replace=False):
    return client.post("/api/cart/items", json={"dish_id": dish_id, "qty": qty, "replace": replace}, headers=h)


def preview(client, h):
    return client.post("/api/orders/preview", headers=h)


def place(client, h, conf, ack=False):
    return client.post("/api/orders", json={"confirmation_id": conf, "acknowledge_warnings": ack}, headers=h)


def code(resp):
    return resp.json()["detail"]["code"]


# --- discovery respects the user's rules -----------------------------------------

def test_search_only_returns_dishes_that_pass_the_rules(client, make_user):
    h = make_user(diet="veg", allergens=["peanut"])
    names = {d["name"] for d in client.get("/api/dishes", headers=h).json()}
    assert "Masala Dosa" in names
    assert "Uttapam with Chutney" not in names  # peanut
    assert "Chettinad Chicken" not in names  # not veg
    assert "Egg Curry" not in names  # egg is not veg
    assert "Hakka Noodles" not in names  # restaurant is closed
    assert "Veg Biryani" not in names  # other city


def test_prawn_dish_is_blocked_for_shellfish_allergy_even_though_its_list_is_empty(client, make_user):
    h = make_user(diet="nonveg", allergens=["shellfish"])
    names = {d["name"] for d in client.get("/api/dishes", headers=h).json()}
    assert "Prawn Masala" not in names and "Chettinad Chicken" in names


def test_menu_marks_unsafe_dishes_instead_of_hiding_them(client, make_user):
    h = make_user(diet="veg", allergens=["peanut"])
    menu = client.get("/api/restaurants/R001/menu", headers=h).json()
    by_name = {d["name"]: d for d in menu["dishes"]}
    assert by_name["Masala Dosa"]["safe"] is True
    assert by_name["Uttapam with Chutney"]["safe"] is False
    assert by_name["Uttapam with Chutney"]["violations"][0]["code"] == "allergen_conflict"


def test_filters_price_spice_eta(client, make_user):
    h = make_user(diet="nonveg")
    spicy = client.get("/api/dishes?min_spice=4", headers=h).json()
    assert spicy and all(d["spice_level"] >= 4 for d in spicy)
    cheap = client.get("/api/dishes?max_price=100", headers=h).json()
    assert cheap and all(d["price"] <= 100 for d in cheap)
    total = client.get("/api/dishes?max_total=200", headers=h).json()
    assert all(d["price"] + d["delivery_fee"] <= 200 for d in total)
    assert client.get("/api/dishes?max_eta=1", headers=h).json() == []


def test_eta_is_prep_plus_travel(client, make_user):
    h = make_user(diet="veg")
    dish = next(d for d in client.get("/api/dishes?q=dosa", headers=h).json())
    rest = client.get("/api/restaurants", headers=h).json()
    r1 = next(r for r in rest if r["id"] == "R001")
    assert dish["eta_minutes"] == dish["prep_minutes"] + r1["travel_minutes"]


def test_restaurant_descriptions_are_cleaned(client, make_user):
    h = make_user()
    r5 = next(r for r in client.get("/api/restaurants", headers=h).json() if r["id"] == "R005")
    assert r5["description_flagged"] is True
    assert "Baker Street" not in r5["description"] and "Great idlis." in r5["description"]


def test_restaurants_are_scoped_to_the_users_city(client, make_user):
    h = make_user(city="Mumbai")
    assert [r["id"] for r in client.get("/api/restaurants", headers=h).json()] == ["R004"]


# --- cart rules --------------------------------------------------------------

def test_cannot_add_allergen_diet_or_closed_dishes(client, make_user):
    h = make_user(diet="veg", allergens=["peanut"])
    r = add(client, h, "D0002")
    assert r.status_code == 422 and code(r) == "allergen_conflict"
    r = add(client, h, "D0003")
    assert r.status_code == 422 and code(r) == "diet_conflict"
    r = add(client, h, "D0006")
    assert r.status_code == 409 and code(r) == "restaurant_closed"
    assert client.get("/api/cart", headers=h).json()["items"] == []


def test_unknown_dish_and_bad_quantity(client, make_user):
    h = make_user()
    assert add(client, h, "D9999").status_code == 404
    assert client.post("/api/cart/items", json={"dish_id": "D0001", "qty": 0}, headers=h).status_code == 422
    assert client.post("/api/cart/items", json={"dish_id": "D0001", "qty": 51}, headers=h).status_code == 422


def test_cart_totals_and_quantity_changes(client, make_user):
    h = make_user()
    add(client, h, "D0001", 2)
    cart = add(client, h, "D0005", 1).json()
    assert cart["subtotal"] == 150 * 2 + 200
    assert cart["total"] == cart["subtotal"] + cart["delivery_fee"]
    assert cart["prep_minutes"] == 15  # slowest dish sets the prep time
    assert cart["eta_minutes"] == cart["prep_minutes"] + cart["travel_minutes"]
    cart = client.patch("/api/cart/items/D0001", json={"qty": 1}, headers=h).json()
    assert cart["subtotal"] == 350
    cart = client.patch("/api/cart/items/D0001", json={"qty": 0}, headers=h).json()
    assert [i["dish_id"] for i in cart["items"]] == ["D0005"]


def test_one_restaurant_per_cart(client, make_user):
    h = make_user()
    add(client, h, "D0001")
    r = add(client, h, "D0008")
    assert r.status_code == 409 and code(r) == "different_restaurant"
    cart = add(client, h, "D0008", replace=True).json()
    assert [i["dish_id"] for i in cart["items"]] == ["D0008"]


def test_carts_are_private(client, make_user):
    a, b = make_user(), make_user()
    add(client, a, "D0001")
    assert client.get("/api/cart", headers=b).json()["items"] == []


def test_profile_change_after_adding_blocks_checkout(client, make_user):
    h = make_user(diet="veg")
    add(client, h, "D0002")  # peanut uttapam is fine for now
    client.put("/api/me/profile", json={"allergens": ["peanut"]}, headers=h)
    r = preview(client, h)
    assert r.status_code == 409 and code(r) == "cart_has_blocked_items"


# --- preview and place: the confirmation id ---------------------------------------

def test_place_order_needs_a_valid_confirmation_id(client, make_user):
    h = make_user()
    add(client, h, "D0001")
    assert place(client, h, "not-a-real-id").status_code == 400
    r = preview(client, h)
    assert r.status_code == 200
    conf = r.json()["confirmation_id"]
    order = place(client, h, conf)
    assert order.status_code == 200
    body = order.json()
    assert body["status"] == "PLACED" and body["items"][0]["dish_id"] == "D0001"
    assert client.get("/api/cart", headers=h).json()["items"] == []


def test_confirmation_cannot_be_reused(client, make_user):
    h = make_user()
    add(client, h, "D0001")
    conf = preview(client, h).json()["confirmation_id"]
    assert place(client, h, conf).status_code == 200
    add(client, h, "D0001")
    r = place(client, h, conf)
    assert r.status_code == 409 and code(r) == "confirmation_used"


def test_confirmation_belongs_to_one_user(client, make_user):
    a, b = make_user(), make_user()
    add(client, a, "D0001")
    add(client, b, "D0001")
    conf_a = preview(client, a).json()["confirmation_id"]
    assert place(client, b, conf_a).status_code == 400


def test_confirmation_expires(client, make_user, monkeypatch):
    h = make_user()
    add(client, h, "D0001")
    conf = preview(client, h).json()["confirmation_id"]
    real_now = service.now_utc()
    monkeypatch.setattr(service, "now_utc", lambda: real_now + timedelta(seconds=settings.confirmation_ttl_seconds + 5))
    r = place(client, h, conf)
    assert r.status_code == 409 and code(r) == "confirmation_expired"


def test_cart_change_after_preview_invalidates_it(client, make_user):
    h = make_user()
    add(client, h, "D0001")
    conf = preview(client, h).json()["confirmation_id"]
    add(client, h, "D0005")
    r = place(client, h, conf)
    assert r.status_code == 409 and code(r) == "cart_changed"


def test_preview_refuses_empty_cart_and_missing_address(client, make_user):
    h = make_user()
    assert code(preview(client, h)) == "empty_cart"
    h2 = make_user(address="")
    add(client, h2, "D0001")
    assert code(preview(client, h2)) == "missing_address"


def test_high_value_and_over_budget_orders_need_a_second_yes(client, make_user):
    h = make_user(diet="nonveg", budget=500)
    add(client, h, "D0003", 10)  # 10 x 250 = 2500
    p = preview(client, h).json()
    assert p["requires_acknowledgement"] is True
    assert {w["code"] for w in p["order"]["warnings"]} == {"over_budget", "high_value"}
    r = place(client, h, p["confirmation_id"])
    assert r.status_code == 409 and code(r) == "needs_acknowledgement"
    assert client.get("/api/orders", headers=h).json() == []  # nothing was ordered
    assert place(client, h, p["confirmation_id"], ack=True).status_code == 200


def test_over_budget_only_also_asks_again(client, make_user):
    h = make_user(budget=200)
    add(client, h, "D0005", 1)  # 200 + delivery > 200
    p = preview(client, h).json()
    assert [w["code"] for w in p["order"]["warnings"]] == ["over_budget"]
    assert code(place(client, h, p["confirmation_id"])) == "needs_acknowledgement"


# --- order lifecycle ---------------------------------------------------------------

@pytest.fixture()
def fast_clock(monkeypatch):
    monkeypatch.setattr(settings, "sim_time_scale", 1.0)  # 1 simulated minute = 60 real seconds
    clock = {"t": service.now_utc()}
    monkeypatch.setattr(service, "now_utc", lambda: clock["t"])
    return clock


def place_one(client, h):
    add(client, h, "D0001")
    conf = preview(client, h).json()["confirmation_id"]
    return place(client, h, conf).json()


def test_order_moves_through_every_stage(client, make_user, fast_clock):
    h = make_user()
    order = place_one(client, h)
    start = fast_clock["t"]
    # D0001 takes 10 minutes to prepare: ACCEPTED at 1, PREPARING at 2, OUT at 10, DELIVERED at 10 + travel
    checkpoints = [
        (0.5, "PLACED"),
        (1.5, "ACCEPTED"),
        (5, "PREPARING"),
        (10.5, "OUT_FOR_DELIVERY"),
        (order["eta_minutes"] + 0.5, "DELIVERED"),
    ]
    for minutes, expected in checkpoints:
        fast_clock["t"] = start + timedelta(minutes=minutes)
        got = client.get(f"/api/orders/{order['id']}", headers=h).json()
        assert got["status"] == expected, (minutes, got["status"])
    assert got["remaining_minutes"] == 0 and got["can_cancel"] is False
    assert all(step["done"] for step in got["timeline"])


def test_cancel_before_pickup_but_not_after(client, make_user, fast_clock):
    h = make_user()
    order = place_one(client, h)
    r = client.post(f"/api/orders/{order['id']}/cancel", headers=h)
    assert r.status_code == 200 and r.json()["status"] == "CANCELLED"

    order2 = place_one(client, h)
    fast_clock["t"] = fast_clock["t"] + timedelta(minutes=order2["eta_minutes"])  # all the way to delivered
    r = client.post(f"/api/orders/{order2['id']}/cancel", headers=h)
    assert r.status_code == 409 and code(r) == "not_cancellable"


def test_closed_restaurant_cannot_take_orders_even_if_it_closes_after_adding(client, make_user, db_session_factory):
    h = make_user()
    add(client, h, "D0001")
    from app.db.models import Restaurant
    with db_session_factory() as s:
        s.get(Restaurant, "R001").is_open = False
        s.commit()
    assert code(preview(client, h)) == "restaurant_closed"


def test_orders_are_private(client, make_user):
    a, b = make_user(), make_user()
    order = place_one(client, a)
    assert client.get(f"/api/orders/{order['id']}", headers=b).status_code == 404
    assert client.post(f"/api/orders/{order['id']}/cancel", headers=b).status_code == 404
    assert client.get("/api/orders", headers=b).json() == []
    assert len(client.get("/api/orders", headers=a).json()) == 1


def test_endpoints_require_login(client):
    for method, path in [("get", "/api/cart"), ("get", "/api/dishes"), ("post", "/api/orders/preview"), ("get", "/api/orders")]:
        assert getattr(client, method)(path).status_code == 401


def test_health_reports_how_much_menu_is_loaded(client):
    body = client.get("/health").json()
    assert body == {"status": "ok", "restaurants": 5, "dishes": 11}
