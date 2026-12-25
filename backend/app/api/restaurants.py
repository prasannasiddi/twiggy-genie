
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.services.restaurant_service import (
    search_restaurants,
    get_restaurant_menu,
)

router = APIRouter(prefix="/api/restaurants", tags=["Restaurants"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("")
def list_restaurants(
    city: str = Query(..., min_length=2),
    cuisine: str | None = None,
    min_rating: float | None = Query(None, ge=0, le=5),
    open_only: bool = True,
    db: Session = Depends(get_db),
):
    restaurants = search_restaurants(
        session=db,
        city=city,
        cuisine=cuisine,
        min_rating=min_rating,
        open_only=open_only,
    )

    return {
        "count": len(restaurants),
        "restaurants": restaurants,
    }


@router.get("/{restaurant_id}/menu")
def restaurant_menu(
    restaurant_id: str,
    diet: str | None = None,
    allergens: list[str] = Query(default=[]),
    max_price: float | None = Query(None, gt=0),
    db: Session = Depends(get_db),
):
    try:
        result = get_restaurant_menu(
            session=db,
            restaurant_id=restaurant_id,
            diet=diet,
            allergens=allergens,
            max_price=max_price,
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found",
        )

    return result
