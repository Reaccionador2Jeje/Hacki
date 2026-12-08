"""Environment-backed configuration with safe defaults."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Settings:
    app_name: str = "Hacki"
    github_client_id: str | None = None
    github_api_url: str = "https://api.github.com"
    github_api_version: str = "2022-11-28"
    request_timeout: float = 15.0

    @classmethod
    def from_env(cls) -> "Settings":
        timeout = float(os.getenv("HACKI_REQUEST_TIMEOUT", "15"))
        if timeout <= 0 or timeout > 120:
            raise ValueError("HACKI_REQUEST_TIMEOUT must be between 0 and 120 seconds")
        return cls(
            github_client_id=os.getenv("HACKI_GITHUB_CLIENT_ID") or None,
            github_api_url=os.getenv("HACKI_GITHUB_API_URL", "https://api.github.com").rstrip("/"),
            request_timeout=timeout,
        )
