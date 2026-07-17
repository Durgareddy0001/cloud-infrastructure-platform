from dataclasses import dataclass


@dataclass
class TerraformResult:
    success: bool
    stage: str
    stdout: str
    stderr: str
    returncode: int
    outputs: dict | None = None