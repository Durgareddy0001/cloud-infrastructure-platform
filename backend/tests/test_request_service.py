import os
import unittest
from unittest.mock import Mock

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

os.environ.setdefault("APP_NAME", "Cloud Platform Test")
os.environ.setdefault("APP_VERSION", "test")
os.environ.setdefault("ENVIRONMENT", "test")
os.environ.setdefault("HOST", "127.0.0.1")
os.environ.setdefault("PORT", "8000")
os.environ.setdefault("DATABASE_URL", "sqlite://")

from app.core.database import Base
from app.models.infrastructure_request import InfrastructureRequest as InfrastructureRequestModel
from app.schemas.request import InfrastructureRequest, RequestStatus
from app.services.request_service import InfrastructureRequestService
from app.services.terraform_result import TerraformResult


class InfrastructureRequestServiceTests(unittest.TestCase):
    def setUp(self):
        engine = create_engine("sqlite://")
        Base.metadata.create_all(engine)
        self.session = sessionmaker(bind=engine)()
        self.request = InfrastructureRequest(
            application_name="payments",
            environment="dev",
            region="asia-south1",
            namespace="payments-dev",
            cpu="2",
            memory="4Gi",
            node_pool="default-pool",
        )
        self.service = InfrastructureRequestService(self.session)
        self.service.terraform_service.provision = Mock(
            return_value=TerraformResult(
                success=True,
                stage="apply",
                stdout="Terraform apply complete.",
                stderr="",
                returncode=0,
                outputs={"cluster_name": "payments-dev-gke"},
            )
        )

    def tearDown(self):
        self.session.close()

    def test_create_and_get_request(self):
        created = self.service.create_request(self.request)

        fetched = self.service.get_request(created.request_id)

        self.assertEqual(fetched.application_name, "payments")
        self.assertEqual(fetched.status, RequestStatus.COMPLETED.value)

    def test_list_and_update_status(self):
        created = self.service.create_request(self.request)

        updated = self.service.update_status(
            created.request_id,
            RequestStatus.IN_PROGRESS,
        )

        self.assertEqual(updated.status, RequestStatus.IN_PROGRESS.value)
        self.assertEqual(len(self.service.get_all_requests()), 1)

    def test_delete_request(self):
        created = self.service.create_request(self.request)
        self.service.update_status(created.request_id, RequestStatus.FAILED)

        self.service.delete_request(created.request_id)

        self.assertEqual(
            self.session.query(InfrastructureRequestModel).count(),
            0,
        )

    def test_unknown_request_returns_not_found(self):
        with self.assertRaisesRegex(Exception, "Infrastructure request not found"):
            self.service.get_request("missing")

    def test_request_requires_at_least_one_resource(self):
        with self.assertRaisesRegex(Exception, "Select at least one resource"):
            InfrastructureRequest(
                application_name="payments",
                environment="dev",
                region="asia-south1",
                namespace=None,
                cpu="2",
                memory="4Gi",
                node_pool="existing-cluster",
            )


if __name__ == "__main__":
    unittest.main()
