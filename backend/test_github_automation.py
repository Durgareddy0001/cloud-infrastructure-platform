import base64
import json
import unittest
from unittest.mock import Mock

from app.schemas.request import InfrastructureRequest
from app.services.github_automation import (
    GitHubAutomationError,
    GitHubAutomationService,
)


class GitHubAutomationServiceTests(unittest.TestCase):
    def setUp(self):
        self.service = GitHubAutomationService()
        self.service.owner = "example"
        self.service.repository = "platform"
        self.service.token = "test-token"
        self.request = InfrastructureRequest(
            application_name="payments",
            environment="dev",
            region="asia-south1",
            namespace="payments-dev",
            cpu="2",
            memory="4Gi",
            node_pool="existing-cluster",
        )

    def test_creates_branch_artifact_and_pull_request(self):
        self.service._request = Mock(
            side_effect=[
                {"object": {"sha": "base-sha"}},
                {"ref": "refs/heads/infrastructure/request-request-id"},
                {"content": {"sha": "artifact-sha"}},
                {"number": 17, "html_url": "https://github.com/example/platform/pull/17"},
            ]
        )

        result = self.service.create_pull_request(self.request, "request-id")

        self.assertEqual(result.pull_request_number, 17)
        self.assertEqual(result.branch, "infrastructure/request-request-id")
        calls = self.service._request.call_args_list
        self.assertEqual(calls[1].args[2]["sha"], "base-sha")
        artifact_payload = json.loads(
            base64.b64decode(calls[2].args[2]["content"]).decode("utf-8")
        )
        self.assertEqual(artifact_payload["application_name"], "payments")
        self.assertTrue(artifact_payload["namespace_required"])
        self.assertEqual(calls[3].args[2]["head"], result.branch)

    def test_requires_github_configuration(self):
        self.service.token = ""

        with self.assertRaisesRegex(GitHubAutomationError, "GITHUB_TOKEN"):
            self.service.create_pull_request(self.request, "request-id")


if __name__ == "__main__":
    unittest.main()
