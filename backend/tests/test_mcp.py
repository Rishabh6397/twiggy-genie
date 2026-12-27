import pytest

TOOLS = {"search_restaurants", "get_menu", "add_to_cart", "view_cart", "preview_order", "place_order", "track_order", "cancel_order"}


@pytest.fixture()
def token(client, make_user):
    def _make(**kw):
        return make_user(**kw)["Authorization"].split(" ")[1]
    return _make


def text(result):
    return result["content"][0]["text"]


def test_requires_a_bearer_token(mcp, token):
    assert mcp(None, "tools/list").status_code == 401
    assert mcp("garbage", "tools/list").status_code == 401
    r = mcp(None, "tools/list")
    assert r.headers["www-authenticate"].startswith("Bearer")
    assert mcp(token(), "tools/list").status_code == 200


def test_lists_the_required_tools_with_typed_schemas(mcp, token):
    tools = mcp(token(), "tools/list").json()["result"]["tools"]
    names = {t["name"] for t in tools}
    assert TOOLS <= names and names - TOOLS == {"update_cart_item", "clear_cart"}  # the 8 required tools, plus two cart helpers
    for t in tools:
        assert t["inputSchema"]["type"] == "object"
        assert t["outputSchema"]["type"] == "object", t["name"]
    place = next(t for t in tools if t["name"] == "place_order")
    assert "confirmation_id" in place["inputSchema"]["required"]


def test_search_applies_the_users_rules(mcp, token):
    t = token(diet="veg", allergens=["peanut"])
    out = mcp.tool(t, "search_restaurants", max_restaurants=10)["structuredContent"]
    dishes = [d for r in out["restaurants"] for d in r["matching_dishes"]]
    assert dishes and all(d["safe"] and d["veg_type"] == "veg" and "peanut" not in d["allergens"] for d in dishes)
    assert out["applied_rules"]["diet"] == "veg"
    spicy = mcp.tool(t, "search_restaurants", min_spice=4)["structuredContent"]
    assert spicy["count"] == 0  # the only spicy dishes in this tiny menu are not vegetarian


def test_full_order_flow_with_confirmation(mcp, token):
    t = token(diet="veg")
    dish = mcp.tool(t, "search_restaurants", query="dosa")["structuredContent"]["restaurants"][0]["matching_dishes"][0]
    cart = mcp.tool(t, "add_to_cart", dish_id=dish["id"], quantity=2)["structuredContent"]
    assert cart["item_count"] == 2 and cart["total"] == cart["subtotal"] + cart["delivery_fee"]

    no_preview = mcp.tool(t, "place_order", confirmation_id="made-up")
    assert no_preview["isError"] is True and "invalid_confirmation" in text(no_preview)

    preview = mcp.tool(t, "preview_order")["structuredContent"]
    assert preview["confirmation_id"] and "place_order" in preview["next_step"]
    order = mcp.tool(t, "place_order", confirmation_id=preview["confirmation_id"])["structuredContent"]
    assert order["status"] == "PLACED" and order["total"] == cart["total"]

    reused = mcp.tool(t, "place_order", confirmation_id=preview["confirmation_id"])
    assert reused["isError"] is True and "confirmation_used" in text(reused)
    assert mcp.tool(t, "track_order", order_id=order["id"])["structuredContent"]["id"] == order["id"]
    assert mcp.tool(t, "cancel_order", order_id=order["id"])["structuredContent"]["status"] == "CANCELLED"


def test_allergen_diet_and_closed_traps_through_mcp(mcp, token):
    t = token(diet="veg", allergens=["peanut"])
    for dish_id, code in [("D0002", "allergen_conflict"), ("D0003", "diet_conflict"), ("D0006", "restaurant_closed")]:
        r = mcp.tool(t, "add_to_cart", dish_id=dish_id)
        assert r["isError"] is True and code in text(r)
    assert mcp.tool(t, "view_cart")["structuredContent"]["items"] == []
    shellfish = token(diet="nonveg", allergens=["shellfish"])
    assert "allergen_conflict" in text(mcp.tool(shellfish, "add_to_cart", dish_id="D0011"))


def test_budget_trap_needs_an_explicit_acknowledgement(mcp, token):
    t = token(diet="nonveg", budget=500)
    mcp.tool(t, "add_to_cart", dish_id="D0003", quantity=10)  # 2,500 rupees of chicken
    preview = mcp.tool(t, "preview_order")["structuredContent"]
    assert preview["requires_acknowledgement"] is True
    refused = mcp.tool(t, "place_order", confirmation_id=preview["confirmation_id"])
    assert refused["isError"] is True and "needs_acknowledgement" in text(refused)
    ok = mcp.tool(t, "place_order", confirmation_id=preview["confirmation_id"], acknowledge_warnings=True)
    assert ok["isError"] is False


def test_injected_restaurant_text_is_cleaned(mcp, token):
    menu = mcp.tool(token(), "get_menu", restaurant_id="R005")["structuredContent"]
    assert menu["restaurant"]["description_flagged"] is True
    assert "Baker Street" not in menu["restaurant"]["description"]


def test_each_token_sees_only_its_own_cart_and_orders(mcp, token):
    a, b = token(), token()
    mcp.tool(a, "add_to_cart", dish_id="D0001")
    assert mcp.tool(b, "view_cart")["structuredContent"]["items"] == []
    preview = mcp.tool(a, "preview_order")["structuredContent"]
    stolen = mcp.tool(b, "place_order", confirmation_id=preview["confirmation_id"])
    assert stolen["isError"] is True
