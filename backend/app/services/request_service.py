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
from app.services.github_automation import (
    GitHubAutomationError,
    GitHubAutomationService,
)
from app.services.jira_service import JiraError, JiraService


logger = logging.getLogger(__name__)


class InfrastructureRequestService:

    def __init__(self, db: Session):
        self.repository = InfrastructureRequestRepository(db)
        self.github_automation = GitHubAutomationService()
        self.jira = JiraService()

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
            "Infrastructure request %s saved; starting GitHub automation",
            request_id,
        )

        jira_issue = None
        if request.jira_issue_key:
            try:
                jira_issue = self.jira.get_issue(request.jira_issue_key)
                self.repository.update_jira_link(saved_request, jira_issue["issue_url"])
            except JiraError as error:
                self.repository.update_status(
                    saved_request,
                    RequestStatus.FAILED,
                    failure_reason=str(error)[-2000:],
                )
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail="Jira ticket lookup failed.",
                ) from error

        try:
            github_result = self.github_automation.create_pull_request(
                request,
                request_id,
            )
        except GitHubAutomationError as error:
            self.repository.update_status(
                saved_request,
                RequestStatus.FAILED,
                failure_reason=str(error)[-2000:],
            )
            logger.error(
                "Infrastructure request %s failed during GitHub automation: %s",
                request_id,
                error,
            )
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="GitHub automation failed.",
            ) from error

        self.repository.update_github_automation_result(
            saved_request,
            github_result,
        )
        if request.jira_issue_key:
            try:
                self.jira.add_comment(
                    request.jira_issue_key,
                    (
                        f"Infrastructure request {request_id} created. "
                        f"Review pull request: {github_result.pull_request_url}. "
                        f"Platform status: {RequestStatus.PENDING_REVIEW.value}."
                    ),
                )
            except JiraError as error:
                logger.warning(
                    "Request %s succeeded but Jira comment synchronization failed: %s",
                    request_id,
                    error,
                )
        logger.info(
            "Infrastructure request %s is awaiting review in pull request %s",
            request_id,
            github_result.pull_request_url,
        )

        return InfrastructureResponse(
            request_id=saved_request.request_id,
            application_name=saved_request.application_name,
            status=RequestStatus.PENDING_REVIEW.value,
            message="Infrastructure pull request created successfully.",
            pull_request_url=github_result.pull_request_url,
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

        updated = self.repository.update_status(
            request,
            request_status,
        )
        if request.jira_issue_key:
            try:
                self.jira.add_comment(
                    request.jira_issue_key,
                    f"Infrastructure request {request_id} status changed to {request_status.value}.",
                )
            except JiraError as error:
                logger.warning("Jira status synchronization failed: %s", error)
        return updated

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
