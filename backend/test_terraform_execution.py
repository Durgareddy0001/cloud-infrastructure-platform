import unittest
from unittest.mock import Mock

from app.schemas.request import InfrastructureRequest
from app.services.terraform_service import TerraformService
from app.services.terraform_result import TerraformResult





class TerraformExecutionTests(unittest.TestCase):
    def test_stops_when_init_fails(self):
        service = TerraformService()
        service.executor.execute = Mock(
            return_value=TerraformResult(
                success=False,
                stage="init",
                stdout="",
                stderr="init failed",
                returncode=1,
            )
        )

        result = service.provision(
            InfrastructureRequest(
                application_name="payments",
                environment="dev",
                region="asia-south1",
                namespace="payments-dev",
                cpu="1",
                memory="2Gi",
                node_pool="default-pool",
            ),
            "f2564e09-d11b-47c3-9f11-739e3fb07b7e",
        )

        self.assertFalse(result.success)
        self.assertEqual(result.stage, "init")

    def test_stops_before_plan_when_workspace_creation_fails(self):
        service = TerraformService()
        service.executor.execute = Mock(
            side_effect=[
                TerraformResult(
                    success=True,
                    stage="init",
                    stdout="initialized",
                    stderr="",
                    returncode=0,
                ),
                TerraformResult(
                    success=False,
                    stage="workspace creation",
                    stdout="",
                    stderr="workspace failed",
                    returncode=1,
                ),
            ]
        )

        result = service.provision(
            InfrastructureRequest(
                application_name="payments",
                environment="dev",
                region="asia-south1",
                namespace="payments-dev",
                cpu="1",
                memory="2Gi",
                node_pool="default-pool",
            ),
            "4c666f8f-af4f-49a3-a156-ae70503f0df2",
        )

        self.assertFalse(result.success)
        self.assertEqual(result.stage, "workspace creation")
        self.assertEqual(service.executor.execute.call_count, 2)

if __name__ == "__main__":
    unittest.main()
