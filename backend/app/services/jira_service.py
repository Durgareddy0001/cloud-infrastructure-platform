import base64
import json
import re
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from app.core.settings import settings


class JiraError(RuntimeError):
    pass


class JiraService:
    SUPPORTED_FIELDS = {
        "application_name", "environment", "region", "namespace", "cpu",
        "memory", "node_pool", "bucket_name", "dataset_id", "service_account_id",
    }

    def __init__(self):
        self.base_url = settings.jira_base_url.rstrip("/")
        self.email = settings.jira_email
        self.token = settings.jira_api_token
        self.cloud_id = settings.jira_cloud_id
        self.api_url = (
            f"https://api.atlassian.com/ex/jira/{self.cloud_id}"
            if self.cloud_id
            else self.base_url
        )

    def get_issue(self, issue_key: str) -> dict:
        issue_key = issue_key.upper()
        payload = self._request(
            "GET", f"/rest/api/3/issue/{quote(issue_key)}?fields=summary,description"
        )
        description = self._adf_text(payload.get("fields", {}).get("description"))
        suggested = self._parse_fields(description)
        return {
            "issue_key": issue_key,
            "issue_url": f"{self.base_url}/browse/{issue_key}",
            "summary": payload.get("fields", {}).get("summary", ""),
            "description": description,
            "suggested_fields": suggested,
        }

    def add_comment(self, issue_key: str, message: str) -> None:
        self._request(
            "POST",
            f"/rest/api/3/issue/{quote(issue_key.upper())}/comment",
            {
                "body": {
                    "type": "doc",
                    "version": 1,
                    "content": [{
                        "type": "paragraph",
                        "content": [{"type": "text", "text": message}],
                    }],
                }
            },
        )

    def _validate(self) -> None:
        missing = [
            name for name, value in (
                ("JIRA_BASE_URL", self.base_url),
                ("JIRA_EMAIL", self.email),
                ("JIRA_API_TOKEN", self.token),
            ) if not value
        ]
        if missing:
            raise JiraError(f"Jira integration is not configured: {', '.join(missing)}.")

    def _request(self, method: str, path: str, payload: dict | None = None) -> dict:
        self._validate()
        auth = base64.b64encode(f"{self.email}:{self.token}".encode()).decode()
        request = Request(
            f"{self.api_url}{path}",
            data=json.dumps(payload).encode() if payload is not None else None,
            method=method,
            headers={
                "Authorization": f"Basic {auth}",
                "Accept": "application/json",
                "Content-Type": "application/json",
            },
        )
        try:
            with urlopen(request, timeout=30) as response:
                body = response.read()
                return json.loads(body.decode()) if body else {}
        except HTTPError as error:
            detail = error.read().decode(errors="replace")
            raise JiraError(f"Jira returned HTTP {error.code}: {detail[:500]}") from error
        except (URLError, TimeoutError) as error:
            raise JiraError(f"Jira request failed: {error}") from error

    def _adf_text(self, value) -> str:
        if isinstance(value, dict):
            text = value.get("text", "")
            children = "\n".join(self._adf_text(item) for item in value.get("content", []))
            return "\n".join(part for part in (text, children) if part)
        if isinstance(value, list):
            return "\n".join(self._adf_text(item) for item in value)
        return value if isinstance(value, str) else ""

    def _parse_fields(self, description: str) -> dict[str, str | bool]:
        result: dict[str, str | bool] = {}
        for line in description.splitlines():
            match = re.match(r"^\s*([a-z_]+)\s*:\s*(.+?)\s*$", line, re.I)
            if not match:
                continue
            key, value = match.group(1).lower(), match.group(2)
            if key in self.SUPPORTED_FIELDS:
                result[key] = value
        for name, required_name in (
            ("bucket_required", "bucket_name"),
            ("bigquery_required", "dataset_id"),
            ("service_account_required", "service_account_id"),
        ):
            result[name] = required_name in result
        return result
