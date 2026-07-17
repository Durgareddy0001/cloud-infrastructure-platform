from enum import Enum

from pydantic import BaseModel, Field


class RequestStatus(str, Enum):
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class InfrastructureRequest(BaseModel):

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

    namespace: str = Field(
        min_length=1,
        max_length=100,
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

    bucket_required: bool = False

    bigquery_required: bool = False

    service_account_required: bool = False


class InfrastructureRequestStatusUpdate(BaseModel):
    status: RequestStatus
