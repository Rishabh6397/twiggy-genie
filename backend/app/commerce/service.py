"""Twiggy commerce logic: search, menus, cart, order preview and placement, tracking.

The REST routes, the Genie assistant and (later) the MCP tools all call these
functions, so every safety rule is enforced in exactly one place.
"""
import hashlib
import json
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.commerce import geo
from app.config import settings
from app.db.models import CartItem, Dish, Order, OrderConfirmation, Restaurant, User
from app.guardrails.rules import (
    dish_violations,
    normalise_allergen,
    order_warnings,
    sanitize_text,
)

STAGES = ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"]
CANCELLABLE = {"PLACED", "ACCEPTED", "PREPARING"}
MAX_QTY = 50


class CommerceError(Exception):
    def __init__(self, code: str, message: str, status: int = 400, **extra):
        super().__init__(message)
        self.code, self.message, self.status, self.extra = code, message, status, extra


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


# --- per-request context -------------------------------------------------

class Ctx:
    """Caches distance per restaurant for one user and applies that user's rules."""

    def __init__(self, user: User, extra_allergens=()):
        self.user = user
        self.city = geo.normalise_city(user.city)
        self.allergens = {normalise_allergen(a) for a in (user.allergens or [])}
        self.allergens |= {normalise_allergen(a) for a in extra_allergens}
        self._km: dict[str, float] = {}

    def km(self, r: Restaurant) -> float:
        if r.id not in self._km:
            city = self.city or geo.normalise_city(r.city) or r.city
            if city in geo.CITY_CENTERS:
                lat, lng = geo.user_location(self.user.address or "", city)
                self._km[r.id] = round(geo.haversine_km(lat, lng, r.lat, r.lng), 1)
            else:
                self._km[r.id] = 4.0
        return self._km[r.id]

    def travel(self, r: Restaurant) -> int:
        return geo.travel_minutes(self.km(r))

    def fee(self, r: Restaurant) -> int:
        return geo.delivery_fee(self.km(r))

    def violations(self, dish: Dish) -> list[dict]:
        return dish_violations(self.user.diet, self.allergens, dish)


# --- serialisers -----------------------------------------------------------

def restaurant_out(r: Restaurant, ctx: Ctx, avg_prep: float | None = None, dish_count=None) -> dict:
    desc, flagged = sanitize_text(r.description)
    out = {
        "id": r.id,
        "name": r.name,
        "city": r.city,
        "cuisine": r.cuisine,
        "description": desc,
        "description_flagged": flagged,
        "rating": r.rating,
        "is_open": bool(r.is_open),
        "open_hours": r.open_hours,
        "price_band": r.price_band,
        "distance_km": ctx.km(r),
        "delivery_fee": ctx.fee(r),
        "travel_minutes": ctx.travel(r),
    }
    if avg_prep is not None:
        out["eta_minutes"] = round(avg_prep) + ctx.travel(r)
    if dish_count is not None:
        out["dish_count"] = dish_count
    return out


def dish_out(d: Dish, r: Restaurant, ctx: Ctx) -> dict:
    violations = ctx.violations(d)
    return {
        "id": d.id,
        "name": d.name,
        "price": d.price,
        "veg_type": d.veg_type,
        "jain_friendly": bool(d.jain_friendly),
        "spice_level": d.spice_level,
        "allergens": list(d.allergens or []),
        "prep_minutes": d.prep_minutes,
        "rating": d.rating,
        "eta_minutes": d.prep_minutes + ctx.travel(r),
        "delivery_fee": ctx.fee(r),
        "safe": not violations,
        "violations": violations,
        "restaurant": {
            "id": r.id,
            "name": r.name,
            "cuisine": r.cuisine,
            "rating": r.rating,
            "is_open": bool(r.is_open),
            "city": r.city,
        },
    }


# --- discovery -------------------------------------------------------------

def _scope(stmt, ctx: Ctx):
    if ctx.city:
        stmt = stmt.where(func.lower(Restaurant.city) == ctx.city.lower())
    return stmt


def cuisines(db: Session, user: User) -> list[dict]:
    ctx = Ctx(user)
    stmt = _scope(
        select(Restaurant.cuisine, func.count(func.distinct(Restaurant.id)), func.count(Dish.id))
        .join(Dish, Dish.restaurant_id == Restaurant.id)
        .group_by(Restaurant.cuisine),
        ctx,
    )
    rows = db.execute(stmt).all()
    return sorted(
        ({"cuisine": c, "restaurants": n, "dishes": m} for c, n, m in rows),
        key=lambda x: x["cuisine"],
    )


def _tokens(q: str | None) -> list[str]:
    return [t for t in (q or "").lower().replace(",", " ").split() if t]


def search_dishes(
    db: Session,
    user: User,
    *,
    q: str | None = None,
    terms: list[str] | None = None,
    match: str = "all",
    cuisine: str | None = None,
    restaurant_id: str | None = None,
    jain_only: bool = False,
    veg_only: bool = False,
    max_price: int | None = None,
    max_total: int | None = None,
    min_spice: int | None = None,
    max_spice: int | None = None,
    max_eta: int | None = None,
    min_rating: float | None = None,
    min_restaurant_rating: float | None = None,
    open_only: bool = True,
    sort: str = "relevance",
    limit: int = 40,
    include_unsafe: bool = False,
    extra_allergens=(),
) -> list[dict]:
    ctx = Ctx(user, extra_allergens)
    stmt = _scope(
        select(Dish, Restaurant).join(Restaurant, Dish.restaurant_id == Restaurant.id), ctx
    )
    if restaurant_id:
        stmt = stmt.where(Restaurant.id == restaurant_id)
    if cuisine:
        stmt = stmt.where(func.lower(Restaurant.cuisine) == cuisine.lower())
    if open_only:
        stmt = stmt.where(Restaurant.is_open.is_(True))
    if max_price is not None:
        stmt = stmt.where(Dish.price <= max_price)
    if min_spice is not None:
        stmt = stmt.where(Dish.spice_level >= min_spice)
    if max_spice is not None:
        stmt = stmt.where(Dish.spice_level <= max_spice)
    if min_rating is not None:
        stmt = stmt.where(Dish.rating >= min_rating)
    if min_restaurant_rating is not None:
        stmt = stmt.where(Restaurant.rating >= min_restaurant_rating)

    tokens = terms if terms is not None else _tokens(q)
    results = []
    for dish, rest in db.execute(stmt).all():
        score = 0
        if tokens:
            # Match the dish name or its cuisine. The restaurant's own name is not a
            # dish: searching "dosa" must not return every item from "Dosa House".
            name, cui = dish.name.lower(), rest.cuisine.lower()
            hits = 0
            for t in tokens:
                if t in name:
                    score += 2
                    hits += 1
                elif t in cui:
                    score += 1
                    hits += 1
            if (match == "all" and hits < len(tokens)) or hits == 0:
                continue
        if veg_only and dish.veg_type != "veg":
            continue
        if jain_only and not (dish.jain_friendly and dish.veg_type == "veg"):
            continue
        item = dish_out(dish, rest, ctx)
        if not item["safe"] and not include_unsafe:
            continue
        if max_eta is not None and item["eta_minutes"] > max_eta:
            continue
        if max_total is not None and dish.price + item["delivery_fee"] > max_total:
            continue
        item["score"] = score
        results.append(item)

    keys = {
        "relevance": lambda x: (-x["score"], -x["rating"], x["price"]),
        "rating": lambda x: (-x["rating"], x["price"]),
        "price_asc": lambda x: (x["price"], -x["rating"]),
        "price_desc": lambda x: (-x["price"], -x["rating"]),
        "eta": lambda x: (x["eta_minutes"], -x["rating"]),
    }
    results.sort(key=keys.get(sort, keys["relevance"]))
    if include_unsafe:  # safe dishes first so callers can slice the useful part
        results.sort(key=lambda x: not x["safe"])
    return results[:limit]


def list_restaurants(
    db: Session,
    user: User,
    *,
    q: str | None = None,
    cuisine: str | None = None,
    min_rating: float | None = None,
    max_eta: int | None = None,
    open_only: bool = False,
    sort: str = "rating",
) -> list[dict]:
    ctx = Ctx(user)
    stmt = _scope(select(Restaurant), ctx)
    if cuisine:
        stmt = stmt.where(func.lower(Restaurant.cuisine) == cuisine.lower())
    if min_rating is not None:
        stmt = stmt.where(Restaurant.rating >= min_rating)
    if open_only:
        stmt = stmt.where(Restaurant.is_open.is_(True))
    stats = {
        rid: (avg, n)
        for rid, avg, n in db.execute(
            select(Dish.restaurant_id, func.avg(Dish.prep_minutes), func.count(Dish.id)).group_by(
                Dish.restaurant_id
            )
        ).all()
    }
    tokens = _tokens(q)
    out = []
    for r in db.scalars(stmt).all():
        hay = f"{r.name} {r.cuisine}".lower()
        if tokens and not all(t in hay for t in tokens):
            continue
        avg, n = stats.get(r.id, (20, 0))
        item = restaurant_out(r, ctx, avg_prep=float(avg), dish_count=n)
        if max_eta is not None and item["eta_minutes"] > max_eta:
            continue
        out.append(item)
    keys = {
        "rating": lambda x: (not x["is_open"], -x["rating"]),
        "eta": lambda x: (not x["is_open"], x["eta_minutes"]),
        "name": lambda x: x["name"],
    }
    out.sort(key=keys.get(sort, keys["rating"]))
    return out


def get_menu(db: Session, user: User, restaurant_id: str) -> dict:
    r = db.get(Restaurant, restaurant_id)
    if not r:
        raise CommerceError("not_found", "Restaurant not found", 404)
    ctx = Ctx(user)
    dishes = db.scalars(select(Dish).where(Dish.restaurant_id == r.id)).all()
    avg = sum(d.prep_minutes for d in dishes) / len(dishes) if dishes else 20
    items = [dish_out(d, r, ctx) for d in dishes]
    items.sort(key=lambda x: (not x["safe"], -x["rating"], x["name"]))
    return {
        "restaurant": restaurant_out(r, ctx, avg_prep=avg, dish_count=len(dishes)),
        "dishes": items,
    }


# --- cart ------------------------------------------------------------------

def _rows(db: Session, user: User):
    return db.execute(
        select(CartItem, Dish, Restaurant)
        .join(Dish, CartItem.dish_id == Dish.id)
        .join(Restaurant, Dish.restaurant_id == Restaurant.id)
        .where(CartItem.user_id == user.id)
        .order_by(CartItem.id)
    ).all()


def view_cart(db: Session, user: User) -> dict:
    rows = _rows(db, user)
    base = {
        "restaurant": None,
        "items": [],
        "item_count": 0,
        "subtotal": 0,
        "delivery_fee": 0,
        "total": 0,
        "eta_minutes": None,
        "prep_minutes": None,
        "travel_minutes": None,
        "address": user.address,
        "city": user.city,
        "budget": user.budget,
        "warnings": [],
        "blocked": False,
        "closed": False,
    }
    if not rows:
        return base
    ctx = Ctx(user)
    rest = rows[0][2]
    items, subtotal = [], 0
    for ci, dish, _ in rows:
        line = dish.price * ci.qty
        subtotal += line
        items.append({
            "dish_id": dish.id,
            "name": dish.name,
            "qty": ci.qty,
            "price": dish.price,
            "line_total": line,
            "veg_type": dish.veg_type,
            "spice_level": dish.spice_level,
            "violations": ctx.violations(dish),
        })
    prep = max(d.prep_minutes for _, d, _ in rows)
    fee = ctx.fee(rest)
    total = subtotal + fee
    base.update(
        restaurant={"id": rest.id, "name": rest.name, "cuisine": rest.cuisine, "is_open": bool(rest.is_open)},
        items=items,
        item_count=sum(i["qty"] for i in items),
        subtotal=subtotal,
        delivery_fee=fee,
        total=total,
        prep_minutes=prep,
        travel_minutes=ctx.travel(rest),
        eta_minutes=prep + ctx.travel(rest),
        warnings=order_warnings(total, user.budget, settings.high_value_threshold),
        blocked=any(i["violations"] for i in items),
        closed=not rest.is_open,
    )
    return base


def add_to_cart(db: Session, user: User, dish_id: str, qty: int = 1, replace: bool = False) -> dict:
    if not 1 <= qty <= MAX_QTY:
        raise CommerceError("invalid_quantity", f"Quantity must be between 1 and {MAX_QTY}", 422)
    row = db.execute(
        select(Dish, Restaurant)
        .join(Restaurant, Dish.restaurant_id == Restaurant.id)
        .where(Dish.id == dish_id)
    ).first()
    if not row:
        raise CommerceError("not_found", "Dish not found", 404)
    dish, rest = row
    if not rest.is_open:
        raise CommerceError("restaurant_closed", f"{rest.name} is closed right now", 409)

    violations = Ctx(user).violations(dish)
    if violations:
        v = violations[0]
        raise CommerceError(v["code"], f"{dish.name}: {v['message'].lower()}. It can't be added to your cart.", 422, violations=violations)

    current = _rows(db, user)
    if current and current[0][2].id != rest.id:
        if not replace:
            raise CommerceError(
                "different_restaurant",
                f"Your cart has items from {current[0][2].name}. Start a new cart from {rest.name}?",
                409,
                current_restaurant=current[0][2].name,
            )
        db.execute(delete(CartItem).where(CartItem.user_id == user.id))

    existing = db.scalar(
        select(CartItem).where(CartItem.user_id == user.id, CartItem.dish_id == dish_id)
    )
    if existing:
        if existing.qty + qty > MAX_QTY:
            raise CommerceError("invalid_quantity", f"At most {MAX_QTY} of one dish per order", 422)
        existing.qty += qty
    else:
        db.add(CartItem(user_id=user.id, dish_id=dish_id, qty=qty))
    db.commit()
    return view_cart(db, user)


def set_quantity(db: Session, user: User, dish_id: str, qty: int) -> dict:
    if not 0 <= qty <= MAX_QTY:
        raise CommerceError("invalid_quantity", f"Quantity must be between 0 and {MAX_QTY}", 422)
    item = db.scalar(select(CartItem).where(CartItem.user_id == user.id, CartItem.dish_id == dish_id))
    if not item:
        raise CommerceError("not_found", "That dish is not in your cart", 404)
    if qty == 0:
        db.delete(item)
    else:
        item.qty = qty
    db.commit()
    return view_cart(db, user)


def clear_cart(db: Session, user: User) -> dict:
    db.execute(delete(CartItem).where(CartItem.user_id == user.id))
    db.commit()
    return view_cart(db, user)


# --- preview and place -------------------------------------------------------

def _cart_hash(user: User, cart: dict) -> str:
    payload = {
        "user": user.id,
        "restaurant": cart["restaurant"]["id"],
        "items": sorted((i["dish_id"], i["qty"], i["price"]) for i in cart["items"]),
        "total": cart["total"],
        "address": user.address,
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


def _assert_orderable(cart: dict) -> None:
    if not cart["items"]:
        raise CommerceError("empty_cart", "Your cart is empty", 409)
    if cart["closed"]:
        raise CommerceError("restaurant_closed", f"{cart['restaurant']['name']} is closed right now", 409)
    if cart["blocked"]:
        bad = next(i for i in cart["items"] if i["violations"])
        raise CommerceError(
            "cart_has_blocked_items",
            f"{bad['name']} no longer fits your profile ({bad['violations'][0]['message'].lower()}). Remove it to continue.",
            409,
        )


def preview_order(db: Session, user: User) -> dict:
    cart = view_cart(db, user)
    _assert_orderable(cart)
    if not user.address.strip():
        raise CommerceError("missing_address", "Add a delivery address in your profile first", 409)
    now = now_utc()
    conf = OrderConfirmation(
        id=uuid.uuid4().hex,
        user_id=user.id,
        cart_hash=_cart_hash(user, cart),
        total=cart["total"],
        created_at=now,
        expires_at=now + timedelta(seconds=settings.confirmation_ttl_seconds),
    )
    db.add(conf)
    db.commit()
    return {
        "confirmation_id": conf.id,
        "expires_at": conf.expires_at.isoformat(),
        "ttl_seconds": settings.confirmation_ttl_seconds,
        "requires_acknowledgement": bool(cart["warnings"]),
        "order": cart,
    }


def place_order(db: Session, user: User, confirmation_id: str, acknowledge_warnings: bool = False) -> dict:
    conf = db.get(OrderConfirmation, confirmation_id)
    if not conf or conf.user_id != user.id:
        raise CommerceError("invalid_confirmation", "Unknown confirmation id. Preview the order first.", 400)
    if conf.used_at is not None:
        raise CommerceError("confirmation_used", "This preview was already used. Preview the order again.", 409)
    now = now_utc()
    if aware(conf.expires_at) < now:
        raise CommerceError("confirmation_expired", "This preview expired. Preview the order again.", 409)

    cart = view_cart(db, user)
    _assert_orderable(cart)
    if _cart_hash(user, cart) != conf.cart_hash:
        raise CommerceError("cart_changed", "Your cart changed after the preview. Preview it again.", 409)
    if cart["warnings"] and not acknowledge_warnings:
        raise CommerceError(
            "needs_acknowledgement",
            "; ".join(w["message"] for w in cart["warnings"]),
            409,
            warnings=cart["warnings"],
        )

    order = Order(
        user_id=user.id,
        restaurant_id=cart["restaurant"]["id"],
        restaurant_name=cart["restaurant"]["name"],
        status="PLACED",
        items=[
            {k: i[k] for k in ("dish_id", "name", "qty", "price", "veg_type")} for i in cart["items"]
        ],
        subtotal=cart["subtotal"],
        delivery_fee=cart["delivery_fee"],
        total=cart["total"],
        address=user.address,
        city=user.city,
        prep_minutes=cart["prep_minutes"],
        travel_minutes=cart["travel_minutes"],
        placed_at=now,
        confirmation_id=conf.id,
    )
    db.add(order)
    conf.used_at = now
    db.execute(delete(CartItem).where(CartItem.user_id == user.id))
    db.commit()
    db.refresh(order)
    return order_out(order, now)


# --- order lifecycle (simulator) -----------------------------------------------

def stage_offsets(order: Order) -> dict[str, float]:
    """Simulated minutes after placing at which each stage begins."""
    out_for_delivery = max(order.prep_minutes, 3)
    return {
        "PLACED": 0,
        "ACCEPTED": 1,
        "PREPARING": 2,
        "OUT_FOR_DELIVERY": out_for_delivery,
        "DELIVERED": out_for_delivery + order.travel_minutes,
    }


def _sim_seconds(minutes: float) -> float:
    return minutes * 60 * settings.sim_time_scale


def refresh_order(db: Session, order: Order, now: datetime) -> Order:
    if order.status in ("DELIVERED", "CANCELLED"):
        return order
    offsets = stage_offsets(order)
    elapsed = (now - aware(order.placed_at)).total_seconds()
    status = "PLACED"
    for stage in STAGES:
        if elapsed >= _sim_seconds(offsets[stage]):
            status = stage
    if status != order.status:
        order.status = status
        db.commit()
    return order


def order_out(order: Order, now: datetime) -> dict:
    offsets = stage_offsets(order)
    placed = aware(order.placed_at)
    timeline = []
    reached = STAGES.index(order.status) if order.status in STAGES else -1
    for i, stage in enumerate(STAGES):
        timeline.append({
            "status": stage,
            "done": i <= reached,
            "at": (placed + timedelta(seconds=_sim_seconds(offsets[stage]))).isoformat(),
        })
    eta = offsets["DELIVERED"]
    elapsed_sim = (now - placed).total_seconds() / (60 * settings.sim_time_scale)
    remaining = 0 if order.status in ("DELIVERED", "CANCELLED") else max(0, round(eta - elapsed_sim))
    return {
        "id": order.id,
        "status": order.status,
        "restaurant": {"id": order.restaurant_id, "name": order.restaurant_name},
        "items": order.items,
        "subtotal": order.subtotal,
        "delivery_fee": order.delivery_fee,
        "total": order.total,
        "address": order.address,
        "city": order.city,
        "eta_minutes": round(eta),
        "remaining_minutes": remaining,
        "placed_at": placed.isoformat(),
        "timeline": timeline,
        "can_cancel": order.status in CANCELLABLE,
        "sim_time_scale": settings.sim_time_scale,
    }


def _own_order(db: Session, user: User, order_id: int) -> Order:
    order = db.get(Order, order_id)
    if not order or order.user_id != user.id:
        raise CommerceError("not_found", "Order not found", 404)
    return order


def track_order(db: Session, user: User, order_id: int) -> dict:
    now = now_utc()
    order = refresh_order(db, _own_order(db, user, order_id), now)
    return order_out(order, now)


def list_orders(db: Session, user: User) -> list[dict]:
    now = now_utc()
    orders = db.scalars(select(Order).where(Order.user_id == user.id).order_by(Order.id.desc())).all()
    return [order_out(refresh_order(db, o, now), now) for o in orders]


def cancel_order(db: Session, user: User, order_id: int) -> dict:
    now = now_utc()
    order = refresh_order(db, _own_order(db, user, order_id), now)
    if order.status not in CANCELLABLE:
        raise CommerceError(
            "not_cancellable",
            f"This order is {order.status.replace('_', ' ').lower()} and can't be cancelled now.",
            409,
        )
    order.status = "CANCELLED"
    order.cancelled_at = now
    db.commit()
    return order_out(order, now)


def usuals(db: Session, user: User, limit: int = 3) -> list[dict]:
    """The dishes this user orders most often (from delivered or in-progress orders), for 'my usual'."""
    orders = db.scalars(
        select(Order).where(Order.user_id == user.id, Order.status != "CANCELLED").order_by(Order.id.desc()).limit(30)
    ).all()
    counts: dict[tuple, dict] = {}
    for o in orders:
        for item in o.items:
            key = (o.restaurant_id, item["dish_id"])
            row = counts.setdefault(key, {
                "restaurant_id": o.restaurant_id, "restaurant_name": o.restaurant_name,
                "dish_id": item["dish_id"], "dish_name": item["name"], "times": 0, "usual_qty": item["qty"],
            })
            row["times"] += 1
    return sorted(counts.values(), key=lambda r: -r["times"])[:limit]
