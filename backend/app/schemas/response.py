from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class InfrastructureResponse(BaseModel):
    request_id: str
    application_name: str
    status: str
    message: str
    pull_request_url: Optional[str] = None

class InfrastructureRequestResponse(BaseModel):
    request_id: str
    application_name: str
    environment: str
    region: str
    namespace: str
    cpu: str
    memory: str
    node_pool: str
    storage_bucket: Optional[str] = None
    bigquery_dataset: Optional[str] = None
    service_account: Optional[str] = None
    failure_reason: Optional[str] = None
    github_branch: Optional[str] = None
    github_artifact_path: Optional[str] = None
    pull_request_number: Optional[int] = None
    pull_request_url: Optional[str] = None
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
