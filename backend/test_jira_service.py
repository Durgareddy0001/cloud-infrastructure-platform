import unittest
from unittest.mock import Mock

from app.services.jira_service import JiraError, JiraService


class JiraServiceTests(unittest.TestCase):
    def test_fetches_issue_and_parses_infrastructure_fields(self):
        service = JiraService()
        service.base_url = "https://example.atlassian.net"
        service.email = "developer@example.com"
        service.token = "test-token"
        service._request = Mock(return_value={
            "fields": {
                "summary": "Create payments infrastructure",
                "description": {
                    "type": "doc",
                    "content": [{
                        "type": "paragraph",
                        "content": [{"type": "text", "text": (
                            "application_name: payments\n"
                            "environment: dev\n"
                            "region: asia-south1\n"
                            "namespace: payments-dev\n"
                            "bucket_name: payments-dev-bucket"
                        )}],
                    }],
                },
            }
        })

        issue = service.get_issue("plat-123")

        self.assertEqual(issue["issue_key"], "PLAT-123")
        self.assertEqual(issue["suggested_fields"]["application_name"], "payments")
        self.assertTrue(issue["suggested_fields"]["bucket_required"])
        self.assertFalse(issue["suggested_fields"]["bigquery_required"])

    def test_requires_configuration(self):
        service = JiraService()
        service.base_url = ""
        service.email = ""
        service.token = ""

        with self.assertRaisesRegex(JiraError, "JIRA_BASE_URL"):
            service.get_issue("PLAT-123")


if __name__ == "__main__":
    unittest.main()
