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

    def generate(
        self,
        request: InfrastructureRequest,
    ) -> Path:
        """Create an isolated JSON variable file for one Terraform run.

        JSON avoids unsafe string interpolation into HCL and prevents a request
        from overwriting the checked-in development variables.
        """
        variables = {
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
        with NamedTemporaryFile(
            mode="w",
            suffix=".tfvars.json",
            encoding="utf-8",
            delete=False,
        ) as variable_file:
            json.dump(variables, variable_file)
            return Path(variable_file.name)
