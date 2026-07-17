from pathlib import Path
import subprocess

from app.services.terraform_result import TerraformResult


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

    def execute(self, command: list[str], stage: str) -> TerraformResult:
        try:
            result = subprocess.run(
                command,
                cwd=self.terraform_dir,
                capture_output=True,
                text=True,
                timeout=1800,
                check=False,
            )
        except FileNotFoundError:
            return TerraformResult(
                success=False,
                stage=stage,
                stdout="",
                stderr="Terraform executable was not found on PATH.",
                returncode=127,
            )
        except subprocess.TimeoutExpired as error:
            return TerraformResult(
                success=False,
                stage=stage,
                stdout=error.stdout or "",
                stderr=(error.stderr or "") + "\nTerraform command timed out.",
                returncode=124,
            )

        return TerraformResult(
            success=result.returncode == 0,
            stage=stage,
            stdout=result.stdout,
            stderr=result.stderr,
            returncode=result.returncode,
        )
