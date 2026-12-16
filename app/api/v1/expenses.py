from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from app.api.deps import UserModel, get_current_user, get_expense_service
from app.schemas.expense import (
    ExpenseCreateRequest,
    ExpenseResponse,
    ExpenseUpdateRequest,
)
from app.services.expense_service import (
    ExpenseFilter,
    ExpenseService,
    NotFoundError,
    OwnershipError,
)

router = APIRouter(prefix="/expenses", tags=["expenses"])


@router.post("", response_model=ExpenseResponse, status_code=status.HTTP_201_CREATED)
def create_expense(
    payload: ExpenseCreateRequest,
    current_user: UserModel = Depends(get_current_user),
    service: ExpenseService = Depends(get_expense_service),
) -> ExpenseResponse:
    try:
        entry = service.create_expense(
            user_id=current_user.id,
            category_id=payload.category_id,
            amount=payload.amount,
            spent_date=payload.expense_date,
            note=payload.note,
        )
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except OwnershipError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    assert entry.id is not None
    return ExpenseResponse(
        id=entry.id,
        user_id=entry.user_id,
        category_id=entry.category_id,
        amount=entry.amount,
        expense_date=entry.spent_date,
        note=entry.note,
    )


@router.get("", response_model=list[ExpenseResponse], status_code=status.HTTP_200_OK)
def list_expenses(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    category_id: int | None = Query(default=None, gt=0),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    current_user: UserModel = Depends(get_current_user),
    service: ExpenseService = Depends(get_expense_service),
) -> list[ExpenseResponse]:
    try:
        entries = service.list_expenses(
            user_id=current_user.id,
            filters=ExpenseFilter(
                start_date=start_date,
                end_date=end_date,
                category_id=category_id,
                offset=offset,
                limit=limit,
            ),
        )
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except OwnershipError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    return [
        ExpenseResponse(
            id=e.id,
            user_id=e.user_id,
            category_id=e.category_id,
            amount=e.amount,
            expense_date=e.spent_date,
            note=e.note,
        )
        for e in entries
        if e.id is not None
    ]


@router.patch("/{expense_id}", response_model=ExpenseResponse, status_code=status.HTTP_200_OK)
def update_expense(
    expense_id: int,
    payload: ExpenseUpdateRequest,
    current_user: UserModel = Depends(get_current_user),
    service: ExpenseService = Depends(get_expense_service),
) -> ExpenseResponse:
    try:
        entry = service.update_expense(
            user_id=current_user.id,
            expense_id=expense_id,
            amount=payload.amount,
            category_id=payload.category_id,
            spent_date=payload.expense_date,
            note=payload.note,
        )
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except OwnershipError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    assert entry.id is not None
    return ExpenseResponse(
        id=entry.id,
        user_id=entry.user_id,
        category_id=entry.category_id,
        amount=entry.amount,
        expense_date=entry.spent_date,
        note=entry.note,
    )


@router.delete("/{expense_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_expense(
    expense_id: int,
    current_user: UserModel = Depends(get_current_user),
    service: ExpenseService = Depends(get_expense_service),
) -> Response:
    try:
        service.delete_expense(user_id=current_user.id, expense_id=expense_id)
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except OwnershipError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)