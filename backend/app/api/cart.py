
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies import get_db, get_current_user
from app.models.models import User
from app.schemas.cart import (
    AddCartItemRequest,
    UpdateCartItemRequest,
    CartResponse,
)
from app.services.cart_service import (
    add_item_to_cart,
    update_cart_item_quantity,
    remove_item_from_cart,
    view_cart,
)

router = APIRouter(
    prefix="/api/cart",
    tags=["Shopping Cart"],
)


@router.get("", response_model=CartResponse)
def get_cart(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return view_cart(db, current_user)


@router.post("/items", response_model=CartResponse)
def add_cart_item(
    payload: AddCartItemRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return add_item_to_cart(
        db,
        current_user,
        payload.dish_id,
        payload.quantity,
    )


@router.patch("/items/{dish_id}", response_model=CartResponse)
def update_cart_item(
    dish_id: str,
    payload: UpdateCartItemRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return update_cart_item_quantity(
        db,
        current_user,
        dish_id,
        payload.quantity,
    )


@router.delete("/items/{dish_id}", response_model=CartResponse)
def delete_cart_item(
    dish_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return remove_item_from_cart(db, current_user, dish_id)
