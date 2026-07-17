import json
import subprocess
from pathlib import Path


class TerraformOutputParser:

    def __init__(self):
        self.terraform_dir = (
            Path(__file__)
            .resolve()
            .parents[3]
            / "terraform"
            / "environments"
            / "dev"
        )

    def parse(self) -> dict:

        result = subprocess.run(
            ["terraform", "output", "-json"],
            cwd=self.terraform_dir,
            capture_output=True,
            text=True
        )

        if result.returncode != 0:
            return {}

        try:
            outputs = json.loads(result.stdout)
        except json.JSONDecodeError:
            return {}

        parsed = {}

        for key, value in outputs.items():
            if isinstance(value, dict) and "value" in value:
                parsed[key] = value["value"]

        return parsed
