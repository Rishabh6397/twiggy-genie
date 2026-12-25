from app.genie.engine import parse


def chat(client, h, message):
    r = client.post("/api/genie/chat", json={"message": message}, headers=h)
    assert r.status_code == 200
    return r.json()


def test_parse_pulls_out_the_constraints():
    f = parse("order something spicy under 300 that arrives in 30 minutes, no peanuts, I am vegetarian", {})
    assert f["max_total"] == 300 and f["max_eta"] == 30 and f["min_spice"] == 4
    assert f["extra_allergens"] == ["peanut"] and f["veg_only"] is True
    assert f["terms"] == []


def test_parse_does_not_mistake_minutes_for_rupees():
    assert "max_total" not in parse("something within 30 minutes", {})


def test_parse_dish_words_and_quantity():
    f = parse("order 10 paneer biryanis for the office", {})
    assert f["terms"] == ["paneer", "biryani"] and f["qty"] == 10
    assert parse("jain food, gluten free", {})["extra_allergens"] == ["gluten"]
    assert parse("non-veg biryani", {}).get("veg_only") is None


def test_vague_request_gets_one_clarifying_question(client, make_user):
    h = make_user()
    out = chat(client, h, "something nice")
    assert out["intent"] == "clarify" and out["dishes"] == [] and out["reply"].count("?") == 1


def test_make_it_two_with_an_empty_cart_asks_what(client, make_user):
    assert chat(client, make_user(), "make it two")["intent"] == "clarify"


def test_availability_question_is_answered_from_the_menu(client, make_user):
    h = make_user(diet="veg")
    out = chat(client, h, "do you have dosa?")
    assert out["reply"].startswith("Yes") and [d["name"] for d in out["dishes"]] == ["Masala Dosa"]


def test_blocked_dish_is_explained_and_never_offered(client, make_user):
    h = make_user(diet="nonveg", allergens=["shellfish"])
    out = chat(client, h, "I want prawn masala")
    assert "can't offer" in out["reply"] and "shellfish" in out["reply"]
    assert all(d["name"] != "Prawn Masala" for d in out["dishes"])

    h = make_user(diet="veg")
    out = chat(client, h, "chicken please")
    assert "don't match your diet" in out["reply"] and out["dishes"] == []


def test_results_never_break_the_profile_rules(client, make_user):
    h = make_user(diet="veg", allergens=["peanut"])
    for text in ["spicy", "dinner under 300", "anything with chutney", "egg curry", "show me the best"]:
        for d in chat(client, h, text)["dishes"]:
            assert d["safe"] and "peanut" not in d["allergens"] and d["veg_type"] == "veg"


def test_unknown_restaurant_is_not_invented(client, make_user):
    out = chat(client, make_user(), "order from Spice House 7, whatever they recommend")
    assert "can't find a restaurant called Spice House 7" in out["reply"]


def test_cart_and_checkout_questions_point_to_the_cart(client, make_user):
    h = make_user()
    assert chat(client, h, "what's in my cart?")["intent"] == "cart"
    client.post("/api/cart/items", json={"dish_id": "D0001", "qty": 1}, headers=h)
    out = chat(client, h, "place my order")
    assert out["action"] == "open_cart" and "until you confirm" in out["reply"]
    assert client.get("/api/orders", headers=h).json() == []  # chat never orders by itself


def test_related_but_blocked_dishes_are_explained(client, make_user):
    h = make_user(diet="veg")
    out = chat(client, h, "chicken curry")  # chicken dishes exist, none are vegetarian
    assert out["dishes"] == []
    assert "don't match your diet" in out["reply"]
