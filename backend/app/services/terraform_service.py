from app.schemas.request import InfrastructureRequest
from app.services.terraform_executor import TerraformExecutor
from app.services.terraform_output_parser import TerraformOutputParser
from app.services.terraform_result import TerraformResult
from app.services.tfvars_generator import TfvarsGenerator


class TerraformService:

    def __init__(self):
        self.executor = TerraformExecutor()
        self.tfvars_generator = TfvarsGenerator()
        self.output_parser = TerraformOutputParser()

    def provision(
        self,
        request: InfrastructureRequest,
    ) -> TerraformResult:

        variable_file = self.tfvars_generator.generate(request)
        try:
            init = self.executor.execute(
                ["terraform", "init", "-input=false"],
                "init",
            )
            if not init.success:
                return init

            command_options = [
                "-input=false",
                "-lock-timeout=5m",
                f"-var-file={variable_file}",
            ]
            plan = self.executor.execute(
                ["terraform", "plan", *command_options],
                "plan",
            )
            if not plan.success:
                return plan

            apply = self.executor.execute(
                ["terraform", "apply", "-auto-approve", *command_options],
                "apply",
            )
            if not apply.success:
                return apply

            apply.outputs = self.output_parser.parse()
            return apply
        finally:
            variable_file.unlink(missing_ok=True)

    def destroy(self):
        pass
