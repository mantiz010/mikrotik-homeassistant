from __future__ import annotations

import asyncio
import gzip
import hashlib
import json
import logging
import os
import re
from dataclasses import dataclass
from typing import Any

_LOGGER = logging.getLogger(__name__)


class MikroTikSwitchOSError(Exception):
    """Raised when SwitchOS cannot be reached or parsed."""


@dataclass
class SwitchOSConfig:
    host: str
    username: str
    password: str
    port: int = 80


class MikroTikSwitchOSClient:
    """MikroTik SwitchOS client.

    SwitchOS on CSS switches is very old-school: HTTP/1.0, Digest auth, and
    JavaScript object payloads from *.b endpoints. aiohttp's normal HTTP/1.1
    client is not reliable with these devices, so use a tiny raw HTTP client.
    """

    def __init__(self, config: SwitchOSConfig) -> None:
        self._config = config
        self.device_type = "switchos"

    async def snapshot(self) -> dict[str, Any]:
        sys_data, link_data, stats_data = await asyncio.gather(
            self.get("sys.b"),
            self.get("link.b"),
            self.get("stats.b"),
        )
        interfaces = _build_interfaces(link_data, stats_data)
        identity_name = _string_value(sys_data.get("id")) or self._config.host
        model = _string_value(sys_data.get("brd")) or "SwitchOS"
        version = _version(sys_data)
        return {
            "device_type": "switchos",
            "resource": {
                "board-name": model,
                "version": version,
                "uptime": _scaled_number(sys_data.get("upt"), 100),
                "temperature": _temperature(sys_data.get("temp")),
            },
            "identity": {"name": identity_name},
            "interfaces": interfaces,
            "dhcp_leases": [],
            "routes": [],
            "switchos": {
                "system": sys_data,
                "link": link_data,
                "stats": stats_data,
            },
        }

    async def get(self, path: str) -> dict[str, Any]:
        body = await self._request(path, None)
        if body["status"] == 401:
            challenge = _parse_digest_challenge(body["headers"].get("www-authenticate", ""))
            if not challenge:
                raise MikroTikSwitchOSError("SwitchOS did not provide a usable Digest auth challenge")
            auth = _digest_header(
                self._config.username,
                self._config.password,
                "GET",
                f"/{path.lstrip('/')}",
                challenge,
            )
            body = await self._request(path, auth)

        if body["status"] == 401:
            raise MikroTikSwitchOSError("SwitchOS rejected the username or password")
        if body["status"] >= 400:
            raise MikroTikSwitchOSError(f"SwitchOS HTTP {body['status']}: {body['body'][:120]!r}")
        return _parse_js_object(body["body"])

    async def _request(self, path: str, auth_header: str | None) -> dict[str, Any]:
        request_path = f"/{path.lstrip('/')}"
        headers = [
            f"GET {request_path} HTTP/1.0",
            f"Host: {self._config.host}",
            "Accept: */*",
        ]
        if auth_header:
            headers.append(f"Authorization: {auth_header}")
        raw = ("\r\n".join(headers) + "\r\n\r\n").encode()

        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(self._config.host, self._config.port),
                timeout=5,
            )
            writer.write(raw)
            await writer.drain()
            data = await asyncio.wait_for(reader.read(512 * 1024), timeout=8)
            writer.close()
            await writer.wait_closed()
        except (OSError, asyncio.TimeoutError) as err:
            raise MikroTikSwitchOSError(f"Cannot reach SwitchOS at {self._config.host}: {err}") from err

        head, _, body = data.partition(b"\r\n\r\n")
        head_text = head.decode("iso-8859-1", "replace")
        status_line, *header_lines = head_text.splitlines()
        match = re.match(r"HTTP/\d(?:\.\d)?\s+(\d+)", status_line)
        if not match:
            raise MikroTikSwitchOSError(f"Invalid SwitchOS HTTP response: {status_line!r}")

        headers_map: dict[str, str] = {}
        for line in header_lines:
            if ":" in line:
                key, value = line.split(":", 1)
                headers_map[key.strip().lower()] = value.strip()
        if headers_map.get("content-encoding", "").lower() == "gzip":
            body = gzip.decompress(body)
        return {
            "status": int(match.group(1)),
            "headers": headers_map,
            "body": body.decode("utf-8", "replace").strip(),
        }


def _parse_digest_challenge(header: str) -> dict[str, str]:
    if not header.lower().startswith("digest"):
        return {}
    values: dict[str, str] = {}
    for key, quoted, bare in re.findall(r'(\w+)=(?:"([^"]*)"|([^,\s]+))', header):
        values[key.lower()] = quoted or bare
    return values


def _digest_header(username: str, password: str, method: str, uri: str, challenge: dict[str, str]) -> str:
    realm = challenge["realm"]
    nonce = challenge["nonce"]
    qop = challenge.get("qop", "auth").split(",")[0].strip()
    nc = "00000001"
    cnonce = hashlib.md5(os.urandom(16)).hexdigest()[:16]

    ha1 = hashlib.md5(f"{username}:{realm}:{password}".encode()).hexdigest()
    ha2 = hashlib.md5(f"{method}:{uri}".encode()).hexdigest()
    response = hashlib.md5(f"{ha1}:{nonce}:{nc}:{cnonce}:{qop}:{ha2}".encode()).hexdigest()
    return (
        'Digest username="{username}", realm="{realm}", nonce="{nonce}", uri="{uri}", '
        'algorithm=MD5, response="{response}", qop={qop}, nc={nc}, cnonce="{cnonce}"'
    ).format(
        username=username,
        realm=realm,
        nonce=nonce,
        uri=uri,
        response=response,
        qop=qop,
        nc=nc,
        cnonce=cnonce,
    )


def _parse_js_object(text: str) -> dict[str, Any]:
    if not text:
        return {}
    candidate = text.strip()
    candidate = re.sub(r"([{,]\s*)([A-Za-z_$][\w$]*)(\s*:)", r'\1"\2"\3', candidate)
    candidate = re.sub(r"(?<![\w'\"])0x[0-9A-Fa-f]+", lambda match: str(int(match.group(0), 16)), candidate)
    candidate = candidate.replace("'", '"')
    candidate = re.sub(r",\s*([}\]])", r"\1", candidate)
    try:
        value = json.loads(candidate)
    except json.JSONDecodeError as err:
        _LOGGER.debug("Could not parse SwitchOS payload: %s", text[:240])
        raise MikroTikSwitchOSError(f"Could not parse SwitchOS response: {err}") from err
    return value if isinstance(value, dict) else {}


def _build_interfaces(link_data: dict[str, Any], stats_data: dict[str, Any]) -> list[dict[str, Any]]:
    count = _to_int(link_data.get("prt")) or _max_array_len(link_data, stats_data)
    names = _as_list(link_data.get("nm"))
    links = _as_list(link_data.get("lnk"))
    link_mask = _to_int(link_data.get("lnk"))
    rx_rates = _as_list(stats_data.get("rrb"))
    tx_rates = _as_list(stats_data.get("trb"))
    interfaces: list[dict[str, Any]] = []
    for idx in range(count):
        name = _string_value(names[idx] if idx < len(names) else None) or f"Port {idx + 1}"
        link_state = _to_int(links[idx] if idx < len(links) else None)
        if link_state is None and link_mask is not None:
            link_state = 1 if link_mask & (1 << idx) else 0
        interfaces.append(
            {
                "name": name,
                "running": link_state in (1, 3),
                "switchos-link-state": link_state,
                "rx-byte": _to_int(rx_rates[idx] if idx < len(rx_rates) else None),
                "tx-byte": _to_int(tx_rates[idx] if idx < len(tx_rates) else None),
            }
        )
    return interfaces


def _max_array_len(*objects: dict[str, Any]) -> int:
    lengths = [len(value) for obj in objects for value in obj.values() if isinstance(value, list)]
    return max(lengths, default=0)


def _as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _string_value(value: Any) -> str | None:
    if isinstance(value, str):
        decoded = _decode_hex_text(value)
        return decoded or value
    if value is None:
        return None
    return str(value)


def _decode_hex_text(value: str) -> str | None:
    if len(value) % 2 != 0 or not re.fullmatch(r"[0-9A-Fa-f]+", value):
        return None
    try:
        decoded = bytes.fromhex(value).decode("ascii")
    except (ValueError, UnicodeDecodeError):
        return None
    if not decoded or any(ord(char) < 32 or ord(char) > 126 for char in decoded):
        return None
    return decoded


def _version(data: dict[str, Any]) -> str | None:
    version = _string_value(data.get("ver"))
    build = _string_value(data.get("bld"))
    if version and build:
        return f"{version}.{build}"
    return version


def _temperature(value: Any) -> float | None:
    raw = _to_int(value)
    if raw is None:
        return None
    return raw - 32


def _scaled_number(value: Any, scale: int) -> float | None:
    raw = _to_int(value)
    if raw is None:
        return None
    return raw / scale


def _to_int(value: Any) -> int | None:
    if value is None:
        return None
    try:
        return int(str(value).replace(" ", ""))
    except (TypeError, ValueError):
        return None
