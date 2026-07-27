import logging
from uuid import uuid4

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.repositories.infrastructure_request_repository import (
    InfrastructureRequestRepository,
)
from app.schemas.request import (
    InfrastructureRequest,
    RequestStatus,
)
from app.schemas.response import (
    InfrastructureRequestResponse,
    InfrastructureResponse,
)
from app.services.terraform_service import TerraformService


logger = logging.getLogger(__name__)


class InfrastructureRequestService:

    def __init__(self, db: Session):
        self.repository = InfrastructureRequestRepository(db)
        self.terraform_service = TerraformService()

    # ---------------------------------------------------------
    # Create Request
    # ---------------------------------------------------------
    def create_request(
        self,
        request: InfrastructureRequest,
    ) -> InfrastructureResponse:

        request_id = str(uuid4())

        saved_request = self.repository.create_request(
            request=request,
            request_id=request_id,
        )
        logger.info(
            "Infrastructure request %s saved; starting Terraform provisioning",
            request_id,
        )

        terraform_result = self.terraform_service.provision(
            request,
            request_id,
        )

        if terraform_result.success:

            self.repository.update_provisioning_result(
                request=saved_request,
                outputs=terraform_result.outputs or {},
                terraform_output=terraform_result.stdout,
                status=RequestStatus.COMPLETED,
            )
            logger.info("Infrastructure request %s provisioned successfully", request_id)

        else:

            self.repository.update_status(
                saved_request,
                RequestStatus.FAILED,
                failure_reason=(
                    terraform_result.stderr.strip()
                    or f"Terraform {terraform_result.stage} failed."
                )[-2000:],
            )
            logger.error(
                "Infrastructure request %s failed during Terraform %s (exit code %s)",
                request_id,
                terraform_result.stage,
                terraform_result.returncode,
            )

            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Terraform {terraform_result.stage} failed.",
            )

        return InfrastructureResponse(
            request_id=saved_request.request_id,
            application_name=saved_request.application_name,
            status=RequestStatus.COMPLETED.value,
            message="Infrastructure provisioned successfully.",
        )

    # ---------------------------------------------------------
    # Get All Requests
    # ---------------------------------------------------------
    def get_all_requests(self):
        return self.repository.get_all_requests()

    # ---------------------------------------------------------
    # Get Request
    # ---------------------------------------------------------
    def get_request(
        self,
        request_id: str,
    ) -> InfrastructureRequestResponse:

        request = self.repository.get_request_by_id(
            request_id
        )

        if request is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Infrastructure request not found.",
            )

        return request

    # ---------------------------------------------------------
    # Update Status
    # ---------------------------------------------------------
    def update_status(
        self,
        request_id: str,
        request_status: RequestStatus,
    ) -> InfrastructureRequestResponse:

        request = self.repository.get_request_by_id(
            request_id
        )

        if request is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Infrastructure request not found.",
            )

        return self.repository.update_status(
            request,
            request_status,
        )

    # ---------------------------------------------------------
    # Delete Request
    # ---------------------------------------------------------
    def delete_request(
        self,
        request_id: str,
    ) -> None:

        request = self.repository.get_request_by_id(
            request_id
        )

        if request is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Infrastructure request not found.",
            )

        if request.status == RequestStatus.COMPLETED.value:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Provisioned infrastructure cannot be deleted until a "
                    "Terraform destroy workflow is implemented."
                ),
            )

        self.repository.delete_request(request)
