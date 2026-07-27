import logging

from app.schemas.request import InfrastructureRequest
from app.services.terraform_executor import TerraformExecutor
from app.services.terraform_output_parser import TerraformOutputParser
from app.services.terraform_result import TerraformResult
from app.services.tfvars_generator import TfvarsGenerator


logger = logging.getLogger(__name__)


class TerraformService:

    def __init__(self):
        self.executor = TerraformExecutor()
        self.tfvars_generator = TfvarsGenerator()
        self.output_parser = TerraformOutputParser()

    def provision(
        self,
        request: InfrastructureRequest,
        request_id: str,
    ) -> TerraformResult:

        variable_file = self.tfvars_generator.generate(request)
        workspace = self.executor.workspace_name_for(request_id)
        state_file = self.executor.workspace_state_file_for(request_id)
        terraform_data_dir = self.executor.data_directory_for(request_id)
        logger.info(
            "Starting Terraform provisioning for request=%s application=%s environment=%s "
            "region=%s (bucket=%s, bigquery=%s, service_account=%s)",
            request_id,
            request.application_name,
            request.environment,
            request.region,
            request.bucket_required,
            request.bigquery_required,
            request.service_account_required,
        )
        logger.info("Generated Terraform variable file: %s", variable_file)
        logger.info(
            "Using isolated Terraform workspace %s with state file: %s",
            workspace,
            state_file,
        )
        logger.info("Using isolated Terraform data directory: %s", terraform_data_dir)
        try:
            init = self.executor.execute(
                [
                    "terraform",
                    "init",
                    "-input=false",
                ],
                "init",
                terraform_data_dir,
            )
            if not init.success:
                logger.error("Terraform provisioning stopped during init")
                return init

            workspace_result = self.executor.execute(
                ["terraform", "workspace", "new", workspace],
                "workspace creation",
                terraform_data_dir,
            )
            if not workspace_result.success:
                logger.error("Terraform provisioning stopped during workspace creation")
                return workspace_result

            command_options = [
                "-input=false",
                "-lock-timeout=5m",
                f"-var-file={variable_file}",
            ]
            plan = self.executor.execute(
                ["terraform", "plan", *command_options],
                "plan",
                terraform_data_dir,
            )
            if not plan.success:
                logger.error("Terraform provisioning stopped during plan")
                return plan

            apply = self.executor.execute(
                ["terraform", "apply", "-auto-approve", *command_options],
                "apply",
                terraform_data_dir,
            )
            if not apply.success:
                logger.error("Terraform provisioning stopped during apply")
                return apply

            apply.outputs = self.output_parser.parse(terraform_data_dir)
            logger.info(
                "Terraform provisioning completed; output keys: %s",
                ", ".join(sorted(apply.outputs)) if apply.outputs else "none",
            )
            return apply
        finally:
            variable_file.unlink(missing_ok=True)
            logger.info("Removed temporary Terraform variable file: %s", variable_file)

    def destroy(self):
        pass
