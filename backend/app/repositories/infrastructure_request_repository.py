from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

# Pydantic schema
from app.schemas.request import InfrastructureRequest, RequestStatus
from app.services.github_automation import GitHubAutomationResult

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
            namespace=request.namespace or "",
            region=request.region,
            cpu=request.cpu,
            memory=request.memory,
            node_pool=request.node_pool,
            storage_bucket=request.bucket_name,
            bigquery_dataset=request.dataset_id,
            service_account=request.service_account_id,
            jira_issue_key=request.jira_issue_key,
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
        return (
            self.db.query(InfrastructureRequestModel)
            .order_by(InfrastructureRequestModel.created_at.desc())
            .all()
        )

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
        failure_reason: str | None = None,
    ) -> InfrastructureRequestModel:

        request.status = status.value
        request.failure_reason = failure_reason

        self._commit()
        self.db.refresh(request)

        return request

    def update_jira_link(
        self,
        request: InfrastructureRequestModel,
        issue_url: str,
    ) -> InfrastructureRequestModel:
        request.jira_issue_url = issue_url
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
        request.failure_reason = None

        request.status = status.value

        self._commit()

        self.db.refresh(request)

        return request

    def update_github_automation_result(
        self,
        request: InfrastructureRequestModel,
        result: GitHubAutomationResult,
    ) -> InfrastructureRequestModel:
        request.github_branch = result.branch
        request.github_artifact_path = result.artifact_path
        request.pull_request_number = result.pull_request_number
        request.pull_request_url = result.pull_request_url
        request.failure_reason = None
        request.status = RequestStatus.PENDING_REVIEW.value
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
