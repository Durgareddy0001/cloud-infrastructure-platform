import unittest

from app.services.terraform_service import TerraformService


class TerraformServiceTests(unittest.TestCase):
    def test_uses_the_dev_terraform_directory(self):
        service = TerraformService()
        self.assertTrue(service.executor.terraform_dir.is_dir())


if __name__ == "__main__":
    unittest.main()
