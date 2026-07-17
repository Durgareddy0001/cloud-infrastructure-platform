import json
import unittest

from app.services.tfvars_generator import TfvarsGenerator


class DummyRequest:

    project_id = "jira-terraform-gcp-kdr"

    application_name = "marketing"

    environment = "dev"

    region = "asia-south1"

    bucket_required = True

    bigquery_required = True

    service_account_required = True


class TfvarsGeneratorTests(unittest.TestCase):
    def test_generates_isolated_json_variable_file(self):
        variable_file = TfvarsGenerator().generate(DummyRequest())
        try:
            variables = json.loads(variable_file.read_text())
            self.assertEqual(variables["application_name"], "marketing")
            self.assertTrue(variables["bucket_required"])
        finally:
            variable_file.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
