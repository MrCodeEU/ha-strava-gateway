"""Client for the read API of strava-gateway."""

from typing import Any

import aiohttp


class GatewayError(Exception):
    """The gateway could not be reached or gave an unusable answer."""


class GatewayAuthError(GatewayError):
    """The gateway did not accept the token."""


class GatewayClient:
    """Reads from one gateway."""

    def __init__(self, session: aiohttp.ClientSession, url: str, token: str) -> None:
        self._session = session
        self.url = url.rstrip("/")
        self._headers = {"Authorization": f"Bearer {token}"}

    async def _get(self, path: str, **params: Any) -> Any:
        """Return the decoded answer, or None where there is no such record."""
        try:
            async with self._session.get(
                f"{self.url}/api/v3{path}",
                params=params,
                headers=self._headers,
                # A redirect is a login page in front of the gateway, and
                # following it could hand the token to another host.
                allow_redirects=False,
                timeout=aiohttp.ClientTimeout(total=30),
            ) as response:
                if response.status == 401:
                    raise GatewayAuthError("the token was not accepted")
                if response.status == 404:
                    return None
                if response.status != 200:
                    raise GatewayError(f"the gateway answered {response.status}")
                return await response.json()
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            raise GatewayError(f"cannot reach the gateway: {type(err).__name__}") from err

    async def athlete(self) -> dict[str, Any] | None:
        """The athlete; None until the gateway has read a first activity."""
        return await self._get("/athlete")

    async def activities(self, count: int) -> list[dict[str, Any]]:
        """The newest activities, newest first."""
        answer = await self._get("/athlete/activities", per_page=count)
        if not isinstance(answer, list):
            # Also what a wrong address looks like.
            raise GatewayError("no activity list at this address")
        return answer

    async def activity(self, activity_id: int) -> dict[str, Any] | None:
        """One activity with its details."""
        return await self._get(f"/activities/{int(activity_id)}")

    async def stats(self, athlete_id: int) -> dict[str, Any] | None:
        """Totals per sport."""
        return await self._get(f"/athletes/{int(athlete_id)}/stats")
