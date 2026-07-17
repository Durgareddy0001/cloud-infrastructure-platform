from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

# Pydantic schema
from app.schemas.request import InfrastructureRequest, RequestStatus

# SQLAlchemy model
from app.models.infrastructure_request import (
    InfrastructureRequest as InfrastructureRequestModel,
)


class InfrastructureRequestRepository:

    def __init__(self, db: Session):
        self.db = db

    # ---------------------------------------------------------
    # Create Request
    # ---------------------------------------------------------
    def create_request(
        self,
        request: InfrastructureRequest,
        request_id: str,
    ) -> InfrastructureRequestModel:

        db_request = InfrastructureRequestModel(
            request_id=request_id,
            application_name=request.application_name,
            environment=request.environment,
            namespace=request.namespace,
            region=request.region,
            cpu=request.cpu,
            memory=request.memory,
            node_pool=request.node_pool,
            storage_bucket=None,
            bigquery_dataset=None,
            service_account=None,
            status=RequestStatus.PENDING.value,
        )

        self.db.add(db_request)
        self._commit()
        self.db.refresh(db_request)

        return db_request

    # ---------------------------------------------------------
    # Get All Requests
    # ---------------------------------------------------------
    def get_all_requests(self):
        return self.db.query(InfrastructureRequestModel).all()

    # ---------------------------------------------------------
    # Get Request By Request ID
    # ---------------------------------------------------------
    def get_request_by_id(
        self,
        request_id: str,
    ):
        return (
            self.db.query(InfrastructureRequestModel)
            .filter(
                InfrastructureRequestModel.request_id == request_id
            )
            .first()
        )

    # ---------------------------------------------------------
    # Update Request Status
    # ---------------------------------------------------------
    def update_status(
        self,
        request: InfrastructureRequestModel,
        status: RequestStatus,
    ) -> InfrastructureRequestModel:

        request.status = status.value

        self._commit()
        self.db.refresh(request)

        return request

    # ---------------------------------------------------------
    # Update Provisioning Result
    # ---------------------------------------------------------
    def update_provisioning_result(
        self,
        request: InfrastructureRequestModel,
        outputs: dict,
        terraform_output: str,
        status: RequestStatus,
    ) -> InfrastructureRequestModel:

        request.storage_bucket = outputs.get("bucket_name")

        request.bigquery_dataset = outputs.get("dataset_id")

        request.service_account = outputs.get(
            "service_account_email"
        )

        request.gke_cluster = outputs.get("cluster_name")

        request.kubernetes_namespace = outputs.get(
            "namespace"
        )

        request.terraform_output = terraform_output

        request.status = status.value

        self._commit()

        self.db.refresh(request)

        return request

    # ---------------------------------------------------------
    # Delete Request
    # ---------------------------------------------------------
    def delete_request(
        self,
        request: InfrastructureRequestModel,
    ) -> None:

        self.db.delete(request)

        self._commit()

    # ---------------------------------------------------------
    # Commit Helper
    # ---------------------------------------------------------
    def _commit(self) -> None:
        try:
            self.db.commit()
        except SQLAlchemyError:
            self.db.rollback()
            raise