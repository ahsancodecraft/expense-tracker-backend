from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.api.deps import UserModel, get_current_user, get_expense_service
from app.schemas.expense import CategoryCreateRequest, CategoryResponse
from app.services.expense_service import (
    ConflictError,
    ExpenseService,
    NotFoundError,
    OwnershipError,
)

router = APIRouter(prefix="/categories", tags=["categories"])


@router.post("", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
def create_category(
    payload: CategoryCreateRequest,
    current_user: UserModel = Depends(get_current_user),
    service: ExpenseService = Depends(get_expense_service),
) -> CategoryResponse:
    try:
        cat = service.create_category(user_id=current_user.id, name=payload.name)
    except ConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    assert cat.id is not None
    return CategoryResponse(id=cat.id, user_id=cat.user_id, name=cat.name)


@router.get("", response_model=list[CategoryResponse], status_code=status.HTTP_200_OK)
def list_categories(
    current_user: UserModel = Depends(get_current_user),
    service: ExpenseService = Depends(get_expense_service),
) -> list[CategoryResponse]:
    categories = service.list_categories(user_id=current_user.id)
    return [
        CategoryResponse(id=cat.id, user_id=cat.user_id, name=cat.name)
        for cat in categories
        if cat.id is not None
    ]


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_category(
    category_id: int,
    current_user: UserModel = Depends(get_current_user),
    service: ExpenseService = Depends(get_expense_service),
) -> Response:
    try:
        service.delete_category(user_id=current_user.id, category_id=category_id)
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except OwnershipError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)