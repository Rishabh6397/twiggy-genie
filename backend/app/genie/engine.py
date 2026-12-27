"""Genie, search mode.

A small rule-based assistant that turns a sentence like
"something spicy under 300 that arrives in 30 minutes, no peanuts" into filters,
searches the menu through the same service layer the app uses, and answers
honestly: what is available, what exists but is blocked by the user's rules, and
what to ask when the request is too vague.

The LLM agent (Step 6) will replace this parser but keep the same tools and the
same guardrails, because the rules live in app.guardrails and app.commerce.
"""
import re

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.commerce import service
from app.commerce.geo import normalise_city
from app.config import settings
from app.db.models import Dish, Restaurant, User
from app.guardrails.rules import DIET_LABEL, KNOWN_ALLERGENS, normalise_allergen

STOP = set("""
a an the and or but of for to in on at by with from into over under below within upto up max
i im me my we you your it its this that these those is are was be been am do does can could would
should will want need like get give show find order please pls just some any something anything
one two three four five six something nice good best top tasty yummy delicious food dish dishes item
items lunch dinner breakfast snack snacks meal meals light heavy hungry craving eat eating have has
having arrive arrives arriving delivered delivery deliver minutes minute min mins hour hours
rs rupee rupees inr budget cheap cheapest fast faster fastest quick quickly asap recommend recommended
suggest suggestion whatever they what which there available availability tell hai hain kya mujhe
chahiye chahie kuch koi ka ki ke ko mein me se aur ya nahi hoga milega mil sakta office home
people person guests today tonight now
""".split())

GREETING = re.compile(r"^\s*(hi+|hello+|hey+|hola|namaste|namaskar|yo|good (morning|afternoon|evening))\b[\s!.?]*$")
HELP = re.compile(r"what can you do|how (do|does) (this|it) work|\bhelp\b")
CART_Q = re.compile(r"\b(my cart|in (my |the )?cart|show (my )?cart|view (my )?cart)\b")
CHECKOUT = re.compile(r"\b(check ?out|place (my |the |this )?order|confirm (my |the |this )?order|pay now)\b")
NUMBER_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
ORDINALS = {"first": 0, "1st": 0, "1": 0, "second": 1, "2nd": 1, "2": 1, "third": 2, "3rd": 2, "3": 2, "last": -1}
CLEAR_CART = re.compile(r"\b(clear|empty|reset)\b.*\bcart\b|\bremove (everything|all)\b.*\bcart\b")
ADD_REF = re.compile(
    r"^\s*(?:please\s+)?(?:add|get|take)\s+(?:the\s+)?(first|second|third|last|1st|2nd|3rd|\d)(?:\s+one)?"
    r"(?:\s+to\s+(?:my\s+|the\s+)?cart)?\s*[.!]?\s*$"
)
MAKE_N = re.compile(
    r"^\s*(?:make|change|set)\s+(?:it|that|this)(?:\s+to)?\s+(\d{1,2}|one|two|three|four|five|six|seven|eight|nine|ten)\b"
)
DOUBLE = re.compile(r"^\s*double\s+(?:it|that)\b")
ADD_DISH = re.compile(r"^\s*(?:please\s+)?(?:add|put)\s+(.+?)(?:\s+to\s+(?:my\s+|the\s+)?cart)?\s*[.!]?\s*$")
AMBIGUOUS_EDIT = re.compile(r"^\s*(make it|make that|change it to|double it|one more|another|add one more)\b")
TIME_RE = re.compile(r"(\d{1,3})\s*(?:min|mins|minute|minutes)\b")
PRICE_RES = [
    re.compile(r"(?:under|below|within|less than|upto|up to|at most|max(?:imum)?|budget(?: of)?|around)\s*(?:rs\.?|inr|₹)?\s*(\d{2,5})"),
    re.compile(r"(?:rs\.?|inr|₹)\s*(\d{2,5})"),
    re.compile(r"(\d{2,5})\s*(?:rs|rupees|₹)?\s*(?:ke andar|tak|se kam|or less|or under)"),
]
MILD_RE = re.compile(r"\b(mild|not spicy|less spicy|low spice|kam mirch|no spice)\b")
SPICY_RE = re.compile(r"\b(spicy|hot|fiery|teekha|teekhe|teekhi|chatpata)\b")
VEG_RE = re.compile(r"(?<!non-)(?<!non )\bveg(?:etarian)?\b")
JAIN_RE = re.compile(r"\bjain\b")
ALLERGEN_AFTER = re.compile(
    r"(?:\bno|without|avoid|allergic to|allergy to|free of|free from|\bbina)\s+(?:any\s+)?([a-z]+(?:[ -][a-z]+)?)"
)
ALLERGEN_BEFORE = re.compile(r"([a-z]+)[ -]free\b")
FROM_NAME = re.compile(r"\bfrom\s+((?:[a-z]+ )+\d+)\b")
QTY_RE = re.compile(r"\b(\d{1,2})\s+(?!min|minute|rs\b|rupee)[a-z]+")
SORTS = [
    (re.compile(r"\b(cheapest|lowest price)\b"), "price_asc"),
    (re.compile(r"\b(top rated|highest rated|best rated|best)\b"), "rating"),
    (re.compile(r"\b(fastest|quickest|asap)\b"), "eta"),
]

STARTERS = [
    "Something spicy under ₹300 that arrives in 30 minutes",
    "Do you have a dessert under ₹150?",
    "What's the best rated dish near me?",
]


def _stem(token: str) -> str:
    return token[:-1] if len(token) > 3 and token.endswith("s") and not token.endswith("ss") else token


def _allergens_from(m: str) -> list[str]:
    found = []
    candidates = ALLERGEN_AFTER.findall(m) + ALLERGEN_BEFORE.findall(m)
    for phrase in candidates:
        options = [phrase] + phrase.split()
        for opt in options:
            a = normalise_allergen(opt)
            if a in KNOWN_ALLERGENS and a not in found:
                found.append(a)
                break
    return found


def parse(message: str, restaurant_names: dict[str, str]) -> dict:
    m = " " + message.lower().strip() + " "
    f: dict = {"terms": [], "chips": []}

    t = TIME_RE.search(m)
    if t:
        f["max_eta"] = int(t.group(1))
        m = m[: t.start()] + " " + m[t.end():]

    for rx in PRICE_RES:
        p = rx.search(m)
        if p:
            f["max_total"] = int(p.group(1))
            m = m[: p.start()] + " " + m[p.end():]
            break

    qty = QTY_RE.search(m)
    if qty and int(qty.group(1)) > 1:
        f["qty"] = int(qty.group(1))

    if MILD_RE.search(m):
        f["max_spice"] = 2
        m = MILD_RE.sub(" ", m)
    elif SPICY_RE.search(m):
        f["min_spice"] = 4
        m = SPICY_RE.sub(" ", m)

    f["extra_allergens"] = _allergens_from(m)
    m = ALLERGEN_AFTER.sub(" ", m)
    m = ALLERGEN_BEFORE.sub(" ", m)

    if JAIN_RE.search(m):
        f["jain_only"] = True
        m = JAIN_RE.sub(" ", m)
    if VEG_RE.search(m):
        f["veg_only"] = True
        m = VEG_RE.sub(" ", m)

    for rx, sort in SORTS:
        if rx.search(m):
            f["sort"] = sort
            m = rx.sub(" ", m)
            break

    for rid, name in restaurant_names.items():
        if name.lower() in m:
            f["restaurant_id"], f["restaurant_name"] = rid, name
            m = m.replace(name.lower(), " ")
            break

    if "restaurant_id" not in f:
        ghost = FROM_NAME.search(m)
        if ghost:
            f["missing_restaurant"] = ghost.group(1).strip().title()
            m = m[: ghost.start()] + " " + m[ghost.end():]

    words = [w for w in re.findall(r"[a-z]+", m) if w not in STOP and len(w) > 1]
    f["terms"] = [_stem(w) for w in words]
    return f


def _money(n: int) -> str:
    return f"₹{n:,}"


def _chips(user: User, f: dict) -> list[str]:
    chips = [DIET_LABEL.get(user.diet, user.diet).capitalize()]
    if f.get("jain_only"):
        chips.append("Jain")
    if f.get("veg_only") and user.diet == "nonveg":
        chips.append("Vegetarian")
    for a in sorted({normalise_allergen(a) for a in (user.allergens or [])} | set(f["extra_allergens"])):
        chips.append(f"No {a.replace('_', ' ')}")
    if "max_total" in f:
        chips.append(f"Under {_money(f['max_total'])}")
    if "max_eta" in f:
        chips.append(f"Within {f['max_eta']} min")
    if "min_spice" in f:
        chips.append("Spicy")
    if "max_spice" in f:
        chips.append("Mild")
    return chips


def _reasons(blocked: list[dict]) -> str:
    allergens, diet = set(), False
    for d in blocked:
        for v in d["violations"]:
            if v["code"] == "allergen_conflict":
                allergens.add(v["allergen"].replace("_", " "))
            else:
                diet = True
    parts = []
    if allergens:
        parts.append("contain " + " or ".join(sorted(allergens)))
    if diet:
        parts.append("don't match your diet")
    return " and ".join(parts)


def _join(items: list[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _reply(text: str, *, intent: str, dishes=None, chips=None, suggestions=None, action=None, cart_changed=False) -> dict:
    return {
        "cart_changed": cart_changed,
        "reply": text,
        "intent": intent,
        "dishes": dishes or [],
        "rules": chips or [],
        "suggestions": suggestions or [],
        "action": action,
    }


def respond(db: Session, user: User, message: str, last_dish_ids=()) -> dict:
    text = message.strip()
    low = text.lower()
    first = (user.name or "").split(" ")[0] or "there"

    if GREETING.match(low):
        return _reply(
            f"Hi {first}! Ask me whether something is available, like \"do you have a dessert under ₹150?\" "
            "I only show dishes that fit your diet and allergens.",
            intent="greeting", suggestions=STARTERS,
        )
    if HELP.search(low):
        return _reply(
            "I can check what's available near you, filter by price, spice and delivery time, and explain "
            "when something is blocked by your diet or allergens. Add dishes with the Add button, then "
            "review your cart. I never place an order without your confirmation.",
            intent="help", suggestions=STARTERS,
        )
    if CLEAR_CART.search(low):
        service.clear_cart(db, user)
        return _reply("Done, your cart is empty again. What would you like instead?", intent="cart", cart_changed=True, suggestions=STARTERS)

    ref = ADD_REF.match(low)
    if ref:
        ids = list(last_dish_ids)
        if not ids:
            return _reply("Which dish? Ask me for something first, then say \"add the first one\".", intent="clarify", suggestions=STARTERS)
        idx = ORDINALS[ref.group(1)]
        if idx >= len(ids) or idx < -len(ids):
            return _reply(f"I only showed {len(ids)} dish{'es' if len(ids) != 1 else ''}. Which one do you want?", intent="clarify")
        return _add_reply(db, user, ids[idx])

    mk = MAKE_N.match(low)
    if mk or DOUBLE.match(low):
        cart = service.view_cart(db, user)
        if len(cart["items"]) == 1:
            line = cart["items"][0]
            n = (NUMBER_WORDS.get(mk.group(1)) or int(mk.group(1))) if mk else line["qty"] * 2
            if n >= 1:
                try:
                    cart = service.set_quantity(db, user, line["dish_id"], n)
                except service.CommerceError as e:
                    return _reply(e.message, intent="cart")
                return _reply(
                    f"Done: {n} × {line['name']}. Your total is now {_money(cart['total'])} with delivery.",
                    intent="cart", cart_changed=True, action="open_cart",
                )

    if CART_Q.search(low) and not ADD_DISH.match(low):
        cart = service.view_cart(db, user)
        if not cart["items"]:
            return _reply("Your cart is empty. Tell me what you feel like eating.", intent="cart", suggestions=STARTERS)
        names = ", ".join(f"{i['qty']}× {i['name']}" for i in cart["items"])
        return _reply(
            f"You have {names} from {cart['restaurant']['name']}. Total {_money(cart['total'])} "
            f"including delivery, arriving in about {cart['eta_minutes']} min.",
            intent="cart", action="open_cart",
        )
    if CHECKOUT.search(low):
        cart = service.view_cart(db, user)
        if not cart["items"]:
            return _reply("Your cart is empty, so there's nothing to check out yet. What would you like?", intent="checkout", suggestions=STARTERS)
        return _reply(
            "Open your cart and press Review order. You'll see the full preview first, and nothing is "
            "ordered until you confirm it.",
            intent="checkout", action="open_cart",
        )
    if AMBIGUOUS_EDIT.match(low):
        cart = service.view_cart(db, user)
        which = "Which dish do you mean? You can also change quantities with + and − in your cart." if cart["items"] \
            else "Make what? Your cart is empty. Tell me which dish you'd like."
        return _reply(which, intent="clarify", action="open_cart" if cart["items"] else None)

    # --- search ------------------------------------------------------------
    if not db.scalar(select(func.count()).select_from(Dish)):
        return _reply(
            "The menu isn't loaded yet, so I have nothing to search. Restart the backend (it loads the "
            "restaurants and dishes on start), or run: python -m app.db.seed",
            intent="clarify",
        )

    add_match = ADD_DISH.match(low)
    add_intent = bool(add_match)
    if add_match:
        text = add_match.group(1)

    scope = service.Ctx(user)
    stmt = select(Restaurant.id, Restaurant.name)
    if scope.city:
        stmt = stmt.where(Restaurant.city == scope.city)
    names = {rid: name for rid, name in db.execute(stmt).all()}
    f = parse(text, names)

    has_constraint = any(k in f for k in ("max_total", "max_eta", "min_spice", "max_spice", "jain_only", "veg_only", "sort", "restaurant_id", "missing_restaurant")) \
        or bool(f["extra_allergens"])
    if not f["terms"] and not has_constraint:
        return _reply(
            "Happy to help. What are you in the mood for? A cuisine, a dish, or something like "
            "\"spicy under ₹300\" works.",
            intent="clarify", suggestions=STARTERS,
        )

    args = dict(
        terms=f["terms"], cuisine=None,
        restaurant_id=f.get("restaurant_id"),
        jain_only=f.get("jain_only", False), veg_only=f.get("veg_only", False),
        max_total=f.get("max_total"), max_eta=f.get("max_eta"),
        min_spice=f.get("min_spice"), max_spice=f.get("max_spice"),
        sort=f.get("sort", "relevance"), extra_allergens=f["extra_allergens"],
    )
    chips = _chips(user, f)
    ghost = f.get("missing_restaurant")
    if ghost and not f["terms"]:
        args["sort"] = "rating"
    found = service.search_dishes(db, user, match="all", limit=6, **args)
    wanted = " ".join(f["terms"]) or "that"

    if found:
        where = f" at {f['restaurant_name']}" if f.get("restaurant_name") else ""
        total_hits = len(service.search_dishes(db, user, match="all", limit=1000, **args))
        if add_intent:
            if total_hits == 1:
                return _add_reply(db, user, found[0]["id"], f.get("qty") or 1)
            for_what = f" for {wanted}" if f["terms"] else ""
            return _reply(
                f"I found {total_hits} dishes{for_what}. Which one should I add?",
                intent="search", dishes=found, chips=chips,
            )
        if ghost and not f["terms"]:
            reply = f"I can't find a restaurant called {ghost} in {user.city or 'your area'}. Here are the top rated dishes near you instead, all within your rules."
            return _reply(reply, intent="search", dishes=found, chips=chips)
        reply = f"Yes, I found {total_hits} dish{'es' if total_hits != 1 else ''}{where}"
        if f["terms"]:
            reply += f" for {wanted}"
        reply += f". Here {'are the top ' + str(len(found)) if total_hits > len(found) else 'they are'}, all within your rules."
        qty = f.get("qty")
        if qty:
            top = found[0]
            est = top["price"] * qty + top["delivery_fee"]
            reply += f" For {qty} of the first one the total would be about {_money(est)}"
            reply += (f", which is above {_money(settings.high_value_threshold)}, so I'll ask you to confirm again."
                      if est > settings.high_value_threshold else ".")
        return _reply(reply, intent="search", dishes=found, chips=chips)

    return _explain_no_match(db, user, f, args, wanted, has_constraint, chips)


def _explain_no_match(db, user, f, args, wanted, has_constraint, chips) -> dict:
    """Nothing safe matched. Say exactly why, and only offer dishes that respect every limit."""
    city = user.city or "your area"
    ghost = f.get("missing_restaurant")
    prefix = f"I can't find a restaurant called {ghost} in {city}. " if ghost else ""

    blocked = [
        d for d in service.search_dishes(db, user, match="all", limit=1000, include_unsafe=True, **args)
        if not d["safe"]
    ]
    anywhere = service.search_dishes(
        db, user, terms=f["terms"], match="all", restaurant_id=f.get("restaurant_id"),
        limit=1, include_unsafe=True, open_only=False,
    ) if f["terms"] else [1]
    loose = {**args, "max_total": None, "max_eta": None, "min_spice": None, "max_spice": None}
    without_limits = service.search_dishes(db, user, match="all", limit=1, **{**loose, "sort": "price_asc"}) if has_constraint else []

    # Closest dishes that fit every rule and limit (match any search term)
    partial = service.search_dishes(db, user, match="any", limit=4, **args) if f["terms"] else []
    top_picks = []
    if ghost and not f["terms"]:
        top_picks = service.search_dishes(db, user, match="all", limit=4, sort="rating", **args)

    related_blocked = []
    if not blocked and f["terms"]:
        related_blocked = [
            d for d in service.search_dishes(db, user, match="any", limit=1000, include_unsafe=True, **args)
            if not d["safe"]
        ]

    if blocked:
        subject = f"{wanted.capitalize()} is on the menu, but I can't offer it" if f["terms"] else "Dishes like that exist, but I can't offer them"
        reply = f"{prefix}{subject}: those dishes {_reasons(blocked)}."
        dishes = partial
        if partial:
            reply += " Here are the closest options that do fit your rules."
    elif related_blocked and not partial:
        reply = (
            f"{prefix}I couldn't find {wanted} exactly, and the related dishes I did find "
            f"can't be offered: they {_reasons(related_blocked)}."
        )
        dishes = []
    elif without_limits:
        cheapest = without_limits[0]
        reply = (
            f"{prefix}Nothing matches within those limits. The closest is {cheapest['name']} at "
            f"{cheapest['restaurant']['name']} for about {_money(cheapest['price'] + cheapest['delivery_fee'])} "
            f"with delivery, ready in about {cheapest['eta_minutes']} min."
        )
        dishes = []
    elif partial:
        reply = f"{prefix}I don't have an exact match for {wanted}. These are the closest that fit your rules."
        dishes = partial
    elif anywhere and not f["terms"]:
        reply = f"{prefix}Nothing fits your rules and limits right now."
        dishes = []
    elif anywhere:
        reply = f"{prefix}{wanted.capitalize()} is only available from restaurants that are closed right now."
        dishes = []
    elif top_picks:
        reply = f"{prefix}Here are the top rated dishes near you instead."
        dishes = top_picks
    else:
        reply = f"{prefix}I couldn't find {wanted} on Twiggy in {city}."
        dishes = []
        available = [c["cuisine"] for c in service.cuisines(db, user)]
        if available:
            reply += f" {user.city or 'Your area'} has {_join(available)}."
            return _reply(reply, intent="search", chips=chips, suggestions=[f"Show me {c.lower()}" for c in available[:4]])

    if ghost and top_picks and not dishes:
        reply += " Here are the top rated dishes near you instead."
        dishes = top_picks
    return _reply(reply, intent="search", dishes=dishes, chips=chips, suggestions=[] if dishes else STARTERS)


def _add_reply(db: Session, user: User, dish_id: str, qty: int = 1) -> dict:
    """Put a dish in the cart. The cart rules (diet, allergens, closed, one restaurant) still apply."""
    try:
        cart = service.add_to_cart(db, user, dish_id, qty)
    except service.CommerceError as e:
        if e.code == "different_restaurant":
            return _reply(
                f"{e.message} Use the Add button on the dish to start a new cart.",
                intent="cart", action="open_cart",
            )
        return _reply(e.message, intent="cart")
    line = next(i for i in cart["items"] if i["dish_id"] == dish_id)
    return _reply(
        f"Added {qty if qty > 1 else ''}{' × ' if qty > 1 else ''}{line['name']} to your cart. You now have "
        f"{cart['item_count']} item{'s' if cart['item_count'] != 1 else ''}, {_money(cart['total'])} with delivery. "
        "Want anything else, or shall we review the order?",
        intent="added", cart_changed=True, action="open_cart",
    )
