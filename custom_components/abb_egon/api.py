from __future__ import annotations

import asyncio
import logging
from typing import Any
from urllib.parse import urlencode

import aiohttp

_LOGGER = logging.getLogger(__name__)

class InvalidAuth(Exception):
    """Raised when ABB Egon authentication fails."""


class SessionExpired(aiohttp.ClientError):
    """The module rejected an existing session, not the credentials."""


class ConnectionLost(aiohttp.ClientError):
    """A transport failure; the session must be renewed after reconnecting."""


class ABBEgonClient:
    def __init__(
        self,
        host: str,
        port: int,
        username: str,
        password: str,
        session: aiohttp.ClientSession,
        timeout: int = 15,
    ) -> None:
        self._host = host
        self._port = port
        self._username = username
        self._password = password
        self._session = session
        self._timeout = aiohttp.ClientTimeout(total=timeout)

        self._base_url = f"http://{self._host}:{self._port}"
        self._device: str | None = None
        self._auth_lock = asyncio.Lock()
        self._session_generation = 0

        _LOGGER.debug(
            "ABBEgonClient initialized host=%s port=%s",
            self._host,
            self._port,
        )

    @property
    def device(self) -> str | None:
        return self._device

    @property
    def session_generation(self) -> int:
        """Identify the login attempt, even if ABB reuses a device ID."""
        return self._session_generation

    async def async_invalidate_session(self, generation: int) -> None:
        """Discard only the session that failed, not a newer concurrent login."""
        async with self._auth_lock:
            if self._session_generation == generation:
                self._device = None

    async def _async_http_get(self, path: str, params: dict[str, Any] | None = None) -> str:
        query = urlencode(params or {})
        url = f"{self._base_url}/{path}"
        if query:
            url = f"{url}?{query}"

        _LOGGER.debug("ABB Egon HTTP GET path=%s", path)

        try:
            async with self._session.get(url, timeout=self._timeout) as response:
                text = await response.text(errors="ignore")
                _LOGGER.debug(
                    "ABB Egon HTTP response path=%s status=%s length=%s",
                    path,
                    response.status,
                    len(text),
                )
                response.raise_for_status()
                return text
        except aiohttp.ClientResponseError as err:
            if err.status in (401, 403):
                if path == "authorize.html":
                    raise InvalidAuth("ABB Egon rejected authentication") from None
                raise SessionExpired("ABB Egon rejected the current session") from None
            raise aiohttp.ClientError(f"ABB Egon HTTP error: {err.status}") from None
        except (aiohttp.ClientConnectionError, aiohttp.ClientPayloadError) as err:
            raise ConnectionLost(
                f"ABB Egon connection failed: {type(err).__name__}"
            ) from None
        except aiohttp.ClientError as err:
            raise aiohttp.ClientError(
                f"ABB Egon HTTP request failed: {type(err).__name__}"
            ) from None
        except TimeoutError:
            raise ConnectionLost("ABB Egon HTTP request timed out") from None

    async def async_authorize(self) -> str:
        """Ensure a session exists, sharing login with concurrent requests."""
        async with self._auth_lock:
            if self._device is None:
                await self._async_authorize_locked()
            return self._device

    async def _async_authorize_locked(self) -> str:
        _LOGGER.debug(
            "ABB Egon authorize start url=%s/authorize.html",
            self._base_url,
        )

        text = await self._async_http_get(
            "authorize.html",
            {
                "user": self._username,
                "password": self._password,
            },
        )

        device = text.strip()
        if "=" in device:
            key, value = device.split("=", 1)
            if key.strip().lower() == "device":
                device = value.strip()

        if device.lower() == "no authorization.":
            raise InvalidAuth("ABB Egon rejected authentication")
        if not device:
            raise InvalidAuth("ABB Egon authorization returned empty device id")

        self._device = device
        self._session_generation += 1
        _LOGGER.debug("ABB Egon authorization succeeded")
        return self._device

    async def _async_authenticated_get(
        self,
        path: str,
        extra_params: dict[str, Any] | None = None,
    ) -> str:
        # Share login and capture its generation atomically. Do not hold the
        # lock during a state read: manual actions must not wait for polling.
        async with self._auth_lock:
            if not self._device:
                await self._async_authorize_locked()
            params = dict(extra_params or {})
            params["device"] = self._device
            generation = self._session_generation

        try:
            text = await self._async_http_get(path, params)
            if text.strip().lower() == "no authorization.":
                raise SessionExpired("ABB Egon rejected the current session")
        except (SessionExpired, ConnectionLost):
            await self.async_invalidate_session(generation)
            # Never replay an action here: it may already have executed.
            raise

        _LOGGER.debug(
            "ABB Egon authenticatedget response path=%s responselength=%s",
            path,
            len(text),
        )
        return text

    async def async_get_config(self) -> str:
        _LOGGER.debug("ABB Egon getconfig")
        return await self._async_authenticated_get("config.html")

    async def async_get_state(self, group: int | str) -> str:
        _LOGGER.debug("ABB Egon getstate group=%s", group)
        return await self._async_authenticated_get("state.html", {"group": group})

    async def async_get_all_states(self) -> str:
        _LOGGER.debug("ABB Egon getallstates")
        return await self._async_authenticated_get("state.html", {"group": 0})

    async def async_send_action(self, element_id: str | int, action: str | int) -> str:
        raw_action = str(action).strip()
        normalized = raw_action.lower()

        if normalized.isdigit():
            abb_action = normalized
        else:
            action_map = {
                "press": "ON",
                "on": "ON",
                "off": "OFF",
                "turn_on": "ON",
                "turn_off": "OFF",
                "up": "UP",
                "uprun": "UP",
                "open": "UP",
                "down": "DOWN",
                "downrun": "DOWN",
                "close": "DOWN",
            }

            abb_action = action_map.get(normalized)
            if abb_action is None:
                raise ValueError(f"Unsupported ABB Egon action: {action}")

        _LOGGER.debug(
            "ABB Egon sendaction id=%s action=%s mapped_action=%s",
            element_id,
            raw_action,
            abb_action,
        )

        response = await self._async_authenticated_get(
            "action.html",
            {
                "id": str(element_id),
                "action": abb_action,
            },
        )

        _LOGGER.debug(
            "ABB Egon sendaction response id=%s action=%s length=%s",
            element_id,
            abb_action,
            len(response),
        )
        return response.strip()
