from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status

from ..schemas import HumanReviewItem, HumanReviewUpdate
from ..security.auth import Principal, require_admin_principal
from ..security.human_review import (
    get_human_review_request,
    list_human_review_requests,
    update_human_review_request,
)

router = APIRouter()
ADMIN_PRINCIPAL = Depends(require_admin_principal)


@router.get("", response_model=list[HumanReviewItem])
def list_reviews(
    review_status: Literal["pending", "approved", "rejected", "resolved"] | None = Query(
        default=None,
        alias="status",
    ),
    principal: Principal = ADMIN_PRINCIPAL,
) -> list[HumanReviewItem]:
    _ = principal
    return list_human_review_requests(status=review_status)


@router.get("/{review_id}", response_model=HumanReviewItem)
def get_review(
    review_id: str,
    principal: Principal = ADMIN_PRINCIPAL,
) -> HumanReviewItem:
    _ = principal
    item = get_human_review_request(review_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Human review item not found.")
    return item


@router.patch("/{review_id}", response_model=HumanReviewItem)
def update_review(
    review_id: str,
    update: HumanReviewUpdate,
    principal: Principal = ADMIN_PRINCIPAL,
) -> HumanReviewItem:
    item = update_human_review_request(
        review_id=review_id,
        status=update.status,
        reviewer_id=principal.user_id,
        reviewer_note=update.reviewer_note,
    )
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Human review item not found.")
    return item
