from fastapi import APIRouter, HTTPException, status

from app.schemas.response import JiraIssueResponse
from app.services.jira_service import JiraError, JiraService


router = APIRouter()


@router.get("/jira/issues/{issue_key}", response_model=JiraIssueResponse)
def get_jira_issue(issue_key: str):
    try:
        return JiraService().get_issue(issue_key)
    except JiraError as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(error),
        ) from error
