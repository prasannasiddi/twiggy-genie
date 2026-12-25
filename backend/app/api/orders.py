
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.dependencies import get_db, get_current_user
from app.models.models import User, Order
from app.schemas.order import (
    PreviewOrderRequest,
    PreviewOrderResponse,
    PlaceOrderRequest,
    OrderResponse,
)
  
from app.services.order_service import (
    preview_order,
    place_order,
    advance_order_status,
    cancel_order,
)


router = APIRouter(
    prefix="/api/orders",
    tags=["Orders"],
)


@router.post("/preview", response_model=PreviewOrderResponse)
def create_order_preview(
    payload: PreviewOrderRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return preview_order(
        db=db,
        user=current_user,
        delivery_address=payload.delivery_address,
    )


@router.post("/place", response_model=OrderResponse)
def create_order(
    payload: PlaceOrderRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return place_order(
        db=db,
        user=current_user,
        confirmation_id=payload.confirmation_id,
        high_value_confirmed=payload.high_value_confirmed,
    )


@router.get("/{order_id}", response_model=OrderResponse)
def get_order_status(
    order_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    order = advance_order_status(
        db=db,
        user=current_user,
        order_id=order_id,
    )

    return {
        "order_id": order.id,
        "status": order.status,
        "restaurant_id": order.restaurant_id,
        "total_amount": order.total_amount,
        "delivery_address": order.delivery_address,
        "created_at": order.created_at.isoformat(),
    }


@router.post("/{order_id}/cancel", response_model=OrderResponse)
def cancel_customer_order(
    order_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    order = cancel_order(
        db=db,
        user=current_user,
        order_id=order_id,
    )

    return {
        "order_id": order.id,
        "status": order.status,
        "restaurant_id": order.restaurant_id,
        "total_amount": order.total_amount,
        "delivery_address": order.delivery_address,
        "created_at": order.created_at.isoformat(),
    }