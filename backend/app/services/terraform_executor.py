import logging
import os
from pathlib import Path
import subprocess

from app.services.terraform_result import TerraformResult


logger = logging.getLogger(__name__)


class TerraformExecutor:

    def __init__(self):
        self.terraform_dir = (
            Path(__file__)
            .resolve()
            .parents[3]
            / "terraform"
            / "environments"
            / "dev"
        )

    def execute(
        self,
        command: list[str],
        stage: str,
        terraform_data_dir: Path | None = None,
    ) -> TerraformResult:
        logger.info(
            "Terraform %s started in %s: %s",
            stage,
            self.terraform_dir,
            " ".join(command),
        )
        environment = os.environ.copy()
        if terraform_data_dir is not None:
            environment["TF_DATA_DIR"] = str(terraform_data_dir)
            logger.info("Terraform %s data directory: %s", stage, terraform_data_dir)

        try:
            result = subprocess.run(
                command,
                cwd=self.terraform_dir,
                capture_output=True,
                text=True,
                timeout=1800,
                check=False,
                env=environment,
            )
        except FileNotFoundError:
            logger.exception("Terraform %s could not start: executable not found", stage)
            return TerraformResult(
                success=False,
                stage=stage,
                stdout="",
                stderr="Terraform executable was not found on PATH.",
                returncode=127,
            )
        except subprocess.TimeoutExpired as error:
            logger.error("Terraform %s timed out after 1800 seconds", stage)
            return TerraformResult(
                success=False,
                stage=stage,
                stdout=error.stdout or "",
                stderr=(error.stderr or "") + "\nTerraform command timed out.",
                returncode=124,
            )

        terraform_result = TerraformResult(
            success=result.returncode == 0,
            stage=stage,
            stdout=result.stdout,
            stderr=result.stderr,
            returncode=result.returncode,
        )

        if terraform_result.success:
            logger.info("Terraform %s completed successfully", stage)
        else:
            logger.error(
                "Terraform %s failed with exit code %s",
                stage,
                terraform_result.returncode,
            )

        if terraform_result.stdout.strip():
            logger.info("Terraform %s stdout:\n%s", stage, terraform_result.stdout.strip())
        if terraform_result.stderr.strip():
            log_method = logger.info if terraform_result.success else logger.error
            log_method("Terraform %s stderr:\n%s", stage, terraform_result.stderr.strip())

        return terraform_result

    def workspace_name_for(self, request_id: str) -> str:
        return f"request-{request_id}"

    def workspace_state_file_for(self, request_id: str) -> Path:
        """Return the local backend state path used by one request workspace."""
        workspace = self.workspace_name_for(request_id)
        return self.terraform_dir / "terraform.tfstate.d" / workspace / "terraform.tfstate"

    def data_directory_for(self, request_id: str) -> Path:
        """Return isolated Terraform working data for one request execution."""
        data_directory = (
            self.terraform_dir / ".terraform" / "request-data" / request_id
        )
        data_directory.mkdir(parents=True, exist_ok=True)
        return data_directory
