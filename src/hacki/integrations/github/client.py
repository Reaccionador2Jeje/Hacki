"""Small GitHub REST client using only Python's standard library."""

from __future__ import annotations

import json
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from hacki.core.config import Settings


class GitHubAPIError(RuntimeError):
    """Raised when GitHub returns an error or cannot be reached."""


class GitHubClient:
    def __init__(self, token: str, settings: Settings | None = None) -> None:
        if not token or any(ch.isspace() for ch in token):
            raise ValueError("A valid GitHub access token is required")
        self._token = token
        self._settings = settings or Settings.from_env()

    def _get(self, path: str) -> Any:
        url = f"{self._settings.github_api_url}/{path.lstrip('/')}"
        request = Request(url, headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {self._token}",
            "X-GitHub-Api-Version": self._settings.github_api_version,
            "User-Agent": "Hacki-GitHub-Bridge/0.1",
        })
        try:
            with urlopen(request, timeout=self._settings.request_timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            detail = exc.read(2048).decode("utf-8", errors="replace")
            raise GitHubAPIError(f"GitHub API returned HTTP {exc.code}: {detail}") from exc
        except (URLError, TimeoutError) as exc:
            raise GitHubAPIError(f"Could not reach GitHub: {exc}") from exc

    def get_authenticated_user(self) -> dict[str, Any]:
        return self._get("/user")

    def list_repositories(self, per_page: int = 30) -> list[dict[str, Any]]:
        if not 1 <= per_page <= 100:
            raise ValueError("per_page must be between 1 and 100")
        return self._get(f"/user/repos?sort=updated&per_page={per_page}")

    def get_repository(self, owner: str, repository: str) -> dict[str, Any]:
        return self._get(f"/repos/{quote(owner, safe='')}/{quote(repository, safe='')}")

    def get_file(self, owner: str, repository: str, path: str, ref: str = "main") -> dict[str, Any]:
        encoded_path = "/".join(quote(part, safe="") for part in path.split("/"))
        encoded_ref = quote(ref, safe="")
        return self._get(
            f"/repos/{quote(owner, safe='')}/{quote(repository, safe='')}"
            f"/contents/{encoded_path}?ref={encoded_ref}"
        )
