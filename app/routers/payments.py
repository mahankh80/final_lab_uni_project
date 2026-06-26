from uuid import UUID

from fastapi import APIRouter, Query

from app.core.enums import PaymentRecordStatus
from app.core.exceptions import BadRequestException
from app.schemas.common import ApiResponse, PaginatedResponse
from app.schemas.payment import CreatePaymentRequest, PaymentListQuery, PaymentReceiptResponse, PaymentResponse
from app.services.payment_service import PaymentService
from app.utils.dependencies import AdminUser, CurrentUser, CustomerUser, DbSession

router = APIRouter(prefix="/payments", tags=["Payments"])


def _parse_payment_status(status: str | None) -> PaymentRecordStatus | None:
    if status is None:
        return None
    try:
        return PaymentRecordStatus(status)
    except ValueError as exc:
        raise BadRequestException(
            message="Invalid payment status filter.",
            details={"status": status},
        ) from exc


@router.post("", response_model=ApiResponse[PaymentResponse])
async def create_payment(
    data: CreatePaymentRequest,
    session: DbSession,
    current_user: CustomerUser,
) -> ApiResponse[PaymentResponse]:
    service = PaymentService(session)
    result = await service.create_payment(current_user, data)
    return ApiResponse(message="Payment processed successfully.", data=result)


@router.get("/me", response_model=ApiResponse[PaginatedResponse[PaymentResponse]])
async def list_my_payments(
    session: DbSession,
    current_user: CustomerUser,
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    status: str | None = Query(default=None),
) -> ApiResponse[PaginatedResponse[PaymentResponse]]:
    query = PaymentListQuery(
        page=page,
        size=size,
        status=_parse_payment_status(status),
    )
    service = PaymentService(session)
    result = await service.list_my_payments(current_user, query)
    return ApiResponse(data=result)


@router.get("/admin", response_model=ApiResponse[PaginatedResponse[PaymentResponse]])
async def list_admin_payments(
    session: DbSession,
    _: AdminUser,
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    status: str | None = Query(default=None),
) -> ApiResponse[PaginatedResponse[PaymentResponse]]:
    query = PaymentListQuery(
        page=page,
        size=size,
        status=_parse_payment_status(status),
    )
    service = PaymentService(session)
    result = await service.list_admin_payments(query)
    return ApiResponse(data=result)


@router.get("/{payment_id}", response_model=ApiResponse[PaymentReceiptResponse])
async def get_payment_receipt(
    payment_id: UUID,
    session: DbSession,
    current_user: CurrentUser,
) -> ApiResponse[PaymentReceiptResponse]:
    service = PaymentService(session)
    result = await service.get_payment_receipt(current_user, payment_id)
    return ApiResponse(data=result)
