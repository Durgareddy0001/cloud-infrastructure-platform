from enum import Enum

from pydantic import BaseModel, Field, model_validator


class RequestStatus(str, Enum):
    PENDING = "PENDING"
    PENDING_REVIEW = "PENDING_REVIEW"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class InfrastructureRequest(BaseModel):
    jira_issue_key: str | None = Field(
        default=None,
        max_length=50,
        pattern=r"^[A-Z][A-Z0-9]+-\d+$",
    )

    application_name: str = Field(
        min_length=1,
        max_length=35,
        pattern=r"^[a-z][a-z0-9-]*$",
    )

    environment: str = Field(
        min_length=1,
        max_length=20,
        pattern=r"^(dev|test|staging|prod)$",
    )

    region: str = Field(
        min_length=1,
        max_length=50,
    )

    namespace: str | None = Field(
        default=None,
        max_length=100,
        description="Create a Kubernetes namespace when provided.",
    )

    cpu: str = Field(
        min_length=1,
        max_length=20,
    )

    memory: str = Field(
        min_length=1,
        max_length=20,
    )

    node_pool: str = Field(
        min_length=1,
        max_length=100,
    )

    bucket_required: bool = Field(
        default=False,
        description="Create a Cloud Storage bucket for this request.",
    )

    bucket_name: str | None = Field(default=None, max_length=63)

    bigquery_required: bool = Field(
        default=False,
        description="Create a BigQuery dataset for this request.",
    )

    dataset_id: str | None = Field(default=None, max_length=1024)

    service_account_required: bool = Field(
        default=False,
        description="Create a service account and IAM binding for this request.",
    )

    service_account_id: str | None = Field(default=None, max_length=30)

    @model_validator(mode="after")
    def require_at_least_one_resource(self):
        for field in ("namespace", "bucket_name", "dataset_id", "service_account_id"):
            value = getattr(self, field)
            if value is not None:
                setattr(self, field, value.strip() or None)

        if not any([
            self.namespace,
            self.bucket_required,
            self.bigquery_required,
            self.service_account_required,
        ]):
            raise ValueError(
                "Select at least one resource: provide a namespace or enable "
                "a storage bucket, BigQuery dataset, or service account."
            )

        required_names = {
            "bucket_required": ("bucket_name", "Provide a storage bucket name when bucket creation is True."),
            "bigquery_required": ("dataset_id", "Provide a BigQuery dataset ID when dataset creation is True."),
            "service_account_required": ("service_account_id", "Provide a service account ID when service account creation is True."),
        }
        for required_field, (name_field, message) in required_names.items():
            if getattr(self, required_field) and not getattr(self, name_field):
                raise ValueError(message)

        return self


class InfrastructureRequestStatusUpdate(BaseModel):
    status: RequestStatus
