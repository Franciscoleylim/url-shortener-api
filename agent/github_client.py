from typing import Any

import httpx

API_BASE_URL = "https://api.github.com"
TIMEOUT_SECONDS = 30.0


class GitHubClient:
    def __init__(
        self,
        token: str,
        repository: str,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._repository = repository
        self._client = httpx.Client(
            base_url=API_BASE_URL,
            timeout=TIMEOUT_SECONDS,
            transport=transport,
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
            },
        )

    def get_issue(self, number: int) -> dict[str, Any]:
        response = self._client.get(f"/repos/{self._repository}/issues/{number}")
        response.raise_for_status()
        return response.json()

    def create_comment(self, number: int, body: str) -> dict[str, Any]:
        response = self._client.post(
            f"/repos/{self._repository}/issues/{number}/comments",
            json={"body": body},
        )
        response.raise_for_status()
        return response.json()

    def close(self) -> None:
        self._client.close()
