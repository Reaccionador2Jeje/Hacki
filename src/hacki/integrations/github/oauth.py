"""GitHub OAuth Device Flow; tokens are returned to the caller, never logged."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from hacki.core.config import Settings


class OAuthError(RuntimeError):
    """Raised for OAuth configuration or protocol errors."""


@dataclass(frozen=True, slots=True)
class DeviceCode:
    device_code: str
    user_code: str
    verification_uri: str
    expires_in: int
    interval: int


class GitHubDeviceFlow:
    DEVICE_URL = "https://github.com/login/device/code"
    TOKEN_URL = "https://github.com/login/oauth/access_token"

    def __init__(self, client_id: str | None = None, timeout: float = 15.0) -> None:
        settings = Settings.from_env()
        self.client_id = client_id or settings.github_client_id
        self.timeout = timeout
        if not self.client_id:
            raise OAuthError("Set HACKI_GITHUB_CLIENT_ID to your GitHub OAuth App client ID")

    def _post(self, url: str, values: dict[str, str]) -> dict:
        request = Request(
            url, data=urlencode(values).encode(),
            headers={
                "Accept": "application/json",
                "Content-Type": "application/x-www-form-urlencoded",
                "User-Agent": "Hacki-GitHub-Bridge/0.1",
            }, method="POST",
        )
        try:
            with urlopen(request, timeout=self.timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            raise OAuthError(f"GitHub OAuth returned HTTP {exc.code}") from exc
        except (URLError, TimeoutError) as exc:
            raise OAuthError(f"GitHub OAuth connection failed: {exc}") from exc

    def start(self) -> DeviceCode:
        data = self._post(self.DEVICE_URL, {
            "client_id": self.client_id, "scope": "public_repo",
        })
        if "error" in data:
            raise OAuthError(data.get("error_description", data["error"]))
        return DeviceCode(
            device_code=data["device_code"], user_code=data["user_code"],
            verification_uri=data["verification_uri"],
            expires_in=int(data["expires_in"]), interval=int(data.get("interval", 5)),
        )

    def poll(self, device: DeviceCode) -> str:
        """Wait for authorization and return the access token in memory."""
        deadline = time.monotonic() + device.expires_in
        interval = max(5, device.interval)
        while time.monotonic() < deadline:
            time.sleep(interval)
            data = self._post(self.TOKEN_URL, {
                "client_id": self.client_id,
                "device_code": device.device_code,
                "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
            })
            error = data.get("error")
            if not error and data.get("access_token"):
                return data["access_token"]
            if error == "authorization_pending":
                continue
            if error == "slow_down":
                interval += 5
                continue
            if error in {"expired_token", "access_denied"}:
                raise OAuthError(error)
            raise OAuthError(data.get("error_description", error or "Unknown OAuth response"))
        raise OAuthError("GitHub device authorization expired")
