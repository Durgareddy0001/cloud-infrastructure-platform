import subprocess
import unittest
from unittest.mock import patch

from app.services.terraform_output_parser import TerraformOutputParser



class TerraformOutputParserTests(unittest.TestCase):
    @patch("app.services.terraform_output_parser.subprocess.run")
    def test_parses_terraform_json_output(self, run):
        run.return_value = subprocess.CompletedProcess(
            args=[],
            returncode=0,
            stdout='{"bucket_name": {"value": "example-bucket"}}',
            stderr="",
        )

        self.assertEqual(
            TerraformOutputParser().parse(),
            {"bucket_name": "example-bucket"},
        )


if __name__ == "__main__":
    unittest.main()
