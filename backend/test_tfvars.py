import json
import unittest

from app.services.tfvars_generator import TfvarsGenerator


class DummyRequest:

    project_id = "jira-terraform-gcp-kdr"

    application_name = "marketing"

    environment = "dev"

    namespace = "marketing-dev"

    region = "asia-south1"

    bucket_required = True
    bucket_name = "marketing-bucket"

    bigquery_required = True
    dataset_id = "marketing_dataset"

    service_account_required = True
    service_account_id = "marketing-sa"


class TfvarsGeneratorTests(unittest.TestCase):
    def test_generates_isolated_json_variable_file(self):
        variable_file = TfvarsGenerator().generate(DummyRequest())
        try:
            variables = json.loads(variable_file.read_text())
            self.assertEqual(variables["application_name"], "marketing")
            self.assertEqual(variables["namespace"], "marketing-dev")
            self.assertTrue(variables["namespace_required"])
            self.assertTrue(variables["bucket_required"])
            self.assertEqual(variables["bucket_name"], "marketing-bucket")
        finally:
            variable_file.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
