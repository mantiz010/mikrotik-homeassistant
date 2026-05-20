from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from typing import Any

import aiohttp

_LOGGER = logging.getLogger(__name__)


class MikroTikRestError(Exception):
    """Raised when RouterOS REST API cannot be reached or returns invalid data."""


@dataclass
class MikroTikConfig:
    host: str
    username: str
    password: str
    port: int = 80
    use_ssl: bool = False
    verify_ssl: bool = False

    @property
    def base_url(self) -> str:
        scheme = "https" if self.use_ssl else "http"
        return f"{scheme}://{self.host}:{self.port}/rest"


class MikroTikRestClient:
    """Small RouterOS v7 REST client using Home Assistant's aiohttp stack."""

    def __init__(self, session: aiohttp.ClientSession, config: MikroTikConfig) -> None:
        self._session = session
        self._config = config
        self._auth = aiohttp.BasicAuth(config.username, config.password)

    async def get(self, path: str) -> Any:
        url = f"{self._config.base_url}/{path.lstrip('/')}"
        timeout = aiohttp.ClientTimeout(total=8)
        try:
            async with self._session.get(
                url,
                auth=self._auth,
                ssl=self._config.verify_ssl if self._config.use_ssl else None,
                timeout=timeout,
            ) as resp:
                if resp.status == 401:
                    raise MikroTikRestError("RouterOS rejected the username or password")
                if resp.status >= 400:
                    text = await resp.text()
                    raise MikroTikRestError(f"RouterOS REST {resp.status}: {text[:160]}")
                return await resp.json()
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            raise MikroTikRestError(f"Cannot reach RouterOS REST API: {err}") from err

    async def snapshot(self) -> dict[str, Any]:
        resources, identity, interfaces, dhcp_leases, routes = await asyncio.gather(
            self.get("system/resource"),
            self.get("system/identity"),
            self.get("interface"),
            self.get("ip/dhcp-server/lease"),
            self.get("ip/route"),
        )
        return {
            "resource": _first(resources),
            "identity": _first(identity),
            "interfaces": interfaces if isinstance(interfaces, list) else [],
            "dhcp_leases": dhcp_leases if isinstance(dhcp_leases, list) else [],
            "routes": routes if isinstance(routes, list) else [],
        }


def _first(value: Any) -> dict[str, Any]:
    if isinstance(value, list):
        return value[0] if value and isinstance(value[0], dict) else {}
    return value if isinstance(value, dict) else {}
