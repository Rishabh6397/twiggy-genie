from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.auth.deps import get_current_user
from app.commerce import service
from app.commerce.service import MAX_QTY
from app.db.database import get_db
from app.db.models import User

router = APIRouter(prefix="/api")

SORTS = "relevance|rating|price_asc|price_desc|eta"


class AddItemIn(BaseModel):
    dish_id: str
    qty: int = Field(default=1, ge=1, le=MAX_QTY)
    replace: bool = False  # start a new cart if the current one is from another restaurant


class QtyIn(BaseModel):
    qty: int = Field(ge=0, le=MAX_QTY)


class PlaceIn(BaseModel):
    confirmation_id: str
    acknowledge_warnings: bool = False


@router.get("/cuisines")
def cuisines(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.cuisines(db, user)


@router.get("/restaurants")
def restaurants(
    q: str | None = None,
    cuisine: str | None = None,
    min_rating: float | None = Query(None, ge=0, le=5),
    max_eta: int | None = Query(None, ge=1),
    open_only: bool = False,
    sort: str = Query("rating", pattern="^(rating|eta|name)$"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return service.list_restaurants(
        db, user, q=q, cuisine=cuisine, min_rating=min_rating, max_eta=max_eta,
        open_only=open_only, sort=sort,
    )


@router.get("/restaurants/{restaurant_id}/menu")
def menu(restaurant_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.get_menu(db, user, restaurant_id)


@router.get("/dishes")
def dishes(
    q: str | None = None,
    cuisine: str | None = None,
    restaurant_id: str | None = None,
    veg_only: bool = False,
    max_price: int | None = Query(None, ge=1),
    max_total: int | None = Query(None, ge=1),
    min_spice: int | None = Query(None, ge=0, le=5),
    max_spice: int | None = Query(None, ge=0, le=5),
    max_eta: int | None = Query(None, ge=1),
    min_rating: float | None = Query(None, ge=0, le=5),
    sort: str = Query("relevance", pattern=f"^({SORTS})$"),
    limit: int = Query(40, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Only dishes that pass the user's diet and allergen rules are returned."""
    return service.search_dishes(
        db, user, q=q, cuisine=cuisine, restaurant_id=restaurant_id, veg_only=veg_only,
        max_price=max_price, max_total=max_total, min_spice=min_spice, max_spice=max_spice,
        max_eta=max_eta, min_rating=min_rating, sort=sort, limit=limit,
    )


@router.get("/cart")
def get_cart(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.view_cart(db, user)


@router.post("/cart/items")
def add_item(body: AddItemIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.add_to_cart(db, user, body.dish_id, body.qty, body.replace)


@router.patch("/cart/items/{dish_id}")
def set_qty(dish_id: str, body: QtyIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.set_quantity(db, user, dish_id, body.qty)


@router.delete("/cart")
def clear_cart(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.clear_cart(db, user)


@router.post("/orders/preview")
def preview(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.preview_order(db, user)


@router.post("/orders")
def place(body: PlaceIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.place_order(db, user, body.confirmation_id, body.acknowledge_warnings)


@router.get("/orders")
def orders(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.list_orders(db, user)


@router.get("/orders/{order_id}")
def order(order_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.track_order(db, user, order_id)


@router.post("/orders/{order_id}/cancel")
def cancel(order_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.cancel_order(db, user, order_id)
