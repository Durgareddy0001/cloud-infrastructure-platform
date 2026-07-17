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
            )
        )

        self.assertFalse(result.success)
        self.assertEqual(result.stage, "init")



if __name__ == "__main__":
    unittest.main()
