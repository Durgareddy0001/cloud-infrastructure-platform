import base64
from dataclasses import dataclass
import json
import logging
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from app.core.settings import settings
from app.schemas.request import InfrastructureRequest
from app.services.tfvars_generator import TfvarsGenerator


logger = logging.getLogger(__name__)


class GitHubAutomationError(RuntimeError):
    pass


@dataclass(frozen=True)
class GitHubAutomationResult:
    branch: str
    artifact_path: str
    pull_request_number: int
    pull_request_url: str


class GitHubAutomationService:
    def __init__(self):
        self.owner = settings.github_owner
        self.repository = settings.github_repository
        self.token = settings.github_token
        self.base_branch = settings.github_base_branch
        self.api_url = settings.github_api_url.rstrip("/")
        self.tfvars_generator = TfvarsGenerator()

    def create_pull_request(
        self,
        request: InfrastructureRequest,
        request_id: str,
    ) -> GitHubAutomationResult:
        self._validate_configuration()
        branch = f"infrastructure/request-{request_id}"
        artifact_path = f"terraform/requests/{request_id}.tfvars.json"
        base_ref = self._request("GET", f"/git/ref/heads/{self.base_branch}")
        base_sha = base_ref["object"]["sha"]

        self._request(
            "POST",
            "/git/refs",
            {"ref": f"refs/heads/{branch}", "sha": base_sha},
        )
        self._request(
            "PUT",
            f"/contents/{artifact_path}",
            {
                "message": f"feat: add infrastructure request {request_id}",
                "content": base64.b64encode(
                    self.tfvars_generator.render(request).encode("utf-8")
                ).decode("ascii"),
                "branch": branch,
            },
        )
        pull_request = self._request(
            "POST",
            "/pulls",
            {
                "title": f"Infrastructure request: {request.application_name}",
                "head": branch,
                "base": self.base_branch,
                "body": (
                    f"Automated infrastructure request `{request_id}`.\n\n"
                    f"- Application: `{request.application_name}`\n"
                    f"- Environment: `{request.environment}`\n"
                    f"- Region: `{request.region}`\n\n"
                    "Review and merge this request to continue the GitOps workflow."
                ),
            },
        )
        logger.info(
            "Created GitHub pull request %s for infrastructure request %s",
            pull_request["html_url"],
            request_id,
        )
        return GitHubAutomationResult(
            branch=branch,
            artifact_path=artifact_path,
            pull_request_number=int(pull_request["number"]),
            pull_request_url=str(pull_request["html_url"]),
        )

    def _validate_configuration(self) -> None:
        missing = [
            name
            for name, value in (
                ("GITHUB_TOKEN", self.token),
                ("GITHUB_OWNER", self.owner),
                ("GITHUB_REPOSITORY", self.repository),
            )
            if not value
        ]
        if missing:
            raise GitHubAutomationError(
                f"GitHub automation is not configured: {', '.join(missing)}."
            )

    def _request(
        self,
        method: str,
        path: str,
        payload: dict | None = None,
    ) -> dict:
        body = json.dumps(payload).encode("utf-8") if payload is not None else None
        request = Request(
            f"{self.api_url}/repos/{self.owner}/{self.repository}{path}",
            data=body,
            method=method,
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {self.token}",
                "Content-Type": "application/json",
                "User-Agent": "cloud-infrastructure-platform",
                "X-GitHub-Api-Version": "2022-11-28",
            },
        )
        try:
            with urlopen(request, timeout=30) as response:
                return json.loads(response.read().decode("utf-8"))
        except HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace")
            raise GitHubAutomationError(
                f"GitHub API returned HTTP {error.code}: {detail[:500]}"
            ) from error
        except (URLError, TimeoutError) as error:
            raise GitHubAutomationError(
                f"GitHub API request failed: {error}"
            ) from error
