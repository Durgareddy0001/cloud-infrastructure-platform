from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.request import (
    InfrastructureRequest,
    InfrastructureRequestStatusUpdate,
)
from app.schemas.response import (
    InfrastructureRequestResponse,
    InfrastructureResponse,
)
from app.services.request_service import InfrastructureRequestService

router = APIRouter()


@router.post(
    "/requests",
    response_model=InfrastructureResponse,
)
def create_request(
    request: InfrastructureRequest,
    db: Session = Depends(get_db),
):
    service = InfrastructureRequestService(db)
    return service.create_request(request)


@router.get(
    "/requests",
    response_model=list[InfrastructureRequestResponse],
)
def get_requests(
    db: Session = Depends(get_db),
):
    service = InfrastructureRequestService(db)
    return service.get_all_requests()


@router.get(
    "/requests/{request_id}",
    response_model=InfrastructureRequestResponse,
)
def get_request(
    request_id: str,
    db: Session = Depends(get_db),
):
    service = InfrastructureRequestService(db)
    return service.get_request(request_id)


@router.patch(
    "/requests/{request_id}/status",
    response_model=InfrastructureRequestResponse,
)
def update_request_status(
    request_id: str,
    request: InfrastructureRequestStatusUpdate,
    db: Session = Depends(get_db),
):
    service = InfrastructureRequestService(db)
    return service.update_status(
        request_id=request_id,
        request_status=request.status,
    )


@router.delete(
    "/requests/{request_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_request(
    request_id: str,
    db: Session = Depends(get_db),
) -> Response:

    service = InfrastructureRequestService(db)

    service.delete_request(request_id)

    return Response(status_code=status.HTTP_204_NO_CONTENT)