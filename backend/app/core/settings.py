from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    # ==========================
    # Application Configuration
    # ==========================
    app_name: str
    app_version: str
    environment: str
    host: str
    port: int

    # ==========================
    # Database Configuration
    # ==========================
    database_url: str

    # ==========================
    # GitHub Configuration
    # ==========================
    github_token: str = ""
    github_owner: str = "Durgareddy0001"
    github_repository: str = "cloud-infrastructure-platform"
    github_base_branch: str = "main"
    github_api_url: str = "https://api.github.com"

    # ==========================
    # Jira Configuration
    # ==========================
    jira_base_url: str = ""
    jira_email: str = ""
    jira_api_token: str = ""
    jira_cloud_id: str = "f350b10b-977b-4d33-a4bd-2e2d55c11bc6"

    # ==========================
    # Google Cloud Configuration
    # ==========================
    google_cloud_project: str = ""
    google_application_credentials: str = ""

    # ==========================
    # Gemini Configuration
    # ==========================
    gemini_api_key: str = ""

    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        case_sensitive=False
    )


settings = Settings()
