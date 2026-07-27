import json
from pathlib import Path
from tempfile import NamedTemporaryFile

from app.schemas.request import InfrastructureRequest


class TfvarsGenerator:
    """
    Generates terraform.tfvars dynamically from the
    infrastructure request.
    """

    PROJECT_ID = "jira-terraform-gcp-kdr"
    DEFAULT_ROLE = "roles/storage.objectViewer"

    def variables_for(
        self,
        request: InfrastructureRequest,
    ) -> dict[str, str | bool]:
        return {
            "project_id": self.PROJECT_ID,
            "application_name": request.application_name,
            "namespace": request.namespace or "",
            "namespace_required": request.namespace is not None,
            "environment": request.environment,
            "location": request.region,
            "role": self.DEFAULT_ROLE,
            "bucket_required": request.bucket_required,
            "bucket_name": request.bucket_name or "",
            "bigquery_required": request.bigquery_required,
            "dataset_id": request.dataset_id or "",
            "service_account_required": request.service_account_required,
            "service_account_id": request.service_account_id or "",
        }

    def render(self, request: InfrastructureRequest) -> str:
        """Render deterministic JSON suitable for review in a pull request."""
        return json.dumps(self.variables_for(request), indent=2, sort_keys=True) + "\n"

    def generate(
        self,
        request: InfrastructureRequest,
    ) -> Path:
        """Create an isolated JSON variable file for one Terraform run."""
        with NamedTemporaryFile(
            mode="w",
            suffix=".tfvars.json",
            encoding="utf-8",
            delete=False,
        ) as variable_file:
            variable_file.write(self.render(request))
            return Path(variable_file.name)
