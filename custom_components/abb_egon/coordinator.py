from __future__ import annotations

import asyncio
from datetime import timedelta
import logging
from xml.etree import ElementTree as ET

from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import ConnectionLost, InvalidAuth, SessionExpired
from .const import (
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    MAX_GROUPS,
    OPTION_SCAN_INTERVAL,
    OPTION_SELECTED_ELEMENTS,
)

LOGGER = logging.getLogger(__name__)


class NoExpectedStates(UpdateFailed):
    """No usable state response was received from the configured groups."""


class ABBEgonDataUpdateCoordinator(DataUpdateCoordinator):
    """Coordinator for ABB Egon."""

    def __init__(self, hass, api, entry) -> None:
        self.api = api
        self.entry = entry
        self.config_loaded = False
        self.elements: list[dict] = []
        self.groups: set[int] = set()
        self.element_to_groups: dict[str, set[int]] = {}
        # Serialize state reads, not actions: a manual command must still be sent
        # immediately while the legacy module is answering an earlier read.
        self._state_read_lock = asyncio.Lock()

        scan_interval = entry.options.get(OPTION_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
        self.selected_element_ids: set[str] | None = self._load_selected_elements(entry)

        LOGGER.debug(
            "Coordinator init entryid=%s scaninterval=%s selected=%s",
            entry.entry_id,
            scan_interval,
            self.selected_element_ids,
        )

        super().__init__(
            hass,
            LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=scan_interval),
        )

    @staticmethod
    def _load_selected_elements(entry) -> set[str] | None:
        """Return selected element ids, or None if all elements are polled."""
        raw = entry.options.get(OPTION_SELECTED_ELEMENTS)
        if not raw:
            return None
        return {str(item) for item in raw}

    def _active_groups(self) -> set[int]:
        """Groups that actually need to be polled, based on selection."""
        if self.selected_element_ids is None:
            return self.groups

        active: set[int] = set()
        for element_id in self.selected_element_ids:
            active.update(self.element_to_groups.get(element_id, set()))

        if not active:
            LOGGER.debug(
                "Coordinator no groups resolved for selected elements=%s, falling back to all groups",
                self.selected_element_ids,
            )
            return self.groups

        return active

    def _filtered_elements(self) -> list[dict]:
        """Elements exposed to Home Assistant entities, based on selection."""
        if self.selected_element_ids is None:
            return self.elements
        return [
            element
            for element in self.elements
            if str(element["id"]) in self.selected_element_ids
        ]

    async def _async_update_data(self) -> dict:
        async with self._state_read_lock:
            return await self._async_poll_data()

    async def _async_poll_data(self) -> dict:
        LOGGER.debug(
            "Coordinator update start configloaded=%s authorized=%s",
            self.config_loaded,
            bool(self.api.device),
        )
        try:
            if not self.api.device:
                LOGGER.debug("Coordinator no device token, authorizing")
                await self.api.async_authorize()

            if not self.config_loaded:
                LOGGER.debug("Coordinator config not loaded, loading config")
                await self.async_load_config()

            groups_to_poll = self._active_groups()
            states = await self.async_load_states(groups_to_poll)

            payload = {
                "elements": self._filtered_elements(),
                "states": states,
            }

            LOGGER.debug(
                "Coordinator update success elements=%s states=%s polled_groups=%s",
                len(payload["elements"]),
                len(states),
                sorted(groups_to_poll),
            )
            return payload

        except InvalidAuth as err:
            LOGGER.debug("Coordinator update failed auth err=%s", err, exc_info=True)
            raise ConfigEntryAuthFailed("Invalid authentication with ABB Egon") from err

        except Exception as err:
            LOGGER.debug("Coordinator update failed err=%s", err, exc_info=True)
            raise UpdateFailed(f"Error communicating with ABB Egon: {err}") from err

    async def async_load_config(self) -> None:
        try:
            try:
                xml_text = await self.api.async_get_config()
            except SessionExpired:
                # Config is a read, so one new login and retry is safe.
                xml_text = await self.api.async_get_config()
            LOGGER.debug(
                "Coordinator config raw length=%s snippet=%r",
                len(xml_text),
                xml_text[:500],
            )
            root = ET.fromstring(xml_text)
        except (InvalidAuth, SessionExpired, ConnectionLost):
            raise
        except Exception as err:
            LOGGER.debug("Coordinator config load failed err=%s", err, exc_info=True)
            raise UpdateFailed(f"Unable to load ABB Egon config: {err}") from err

        elements_by_id: dict[str, dict] = {}
        groups: set[int] = set()
        element_to_groups: dict[str, set[int]] = {}

        for elem in root.findall(".//elements/element"):
            try:
                element_id = elem.attrib.get("id")
                element_type = elem.attrib.get("type")
                element_name = elem.attrib.get("name", f"Element {element_id}")

                if not element_id or not element_type:
                    LOGGER.debug(
                        "Coordinator skipping config element missing id/type attribs=%s",
                        dict(elem.attrib),
                    )
                    continue

                item = {
                    "id": str(element_id),
                    "type": element_type,
                    "name": element_name,
                    "group": 0,
                }

                elements_by_id[str(element_id)] = item
                element_to_groups[str(element_id)] = set()

                LOGGER.debug("Coordinator parsed base element=%s", item)

            except Exception as err:
                LOGGER.debug(
                    "Coordinator skipping invalid base config element attribs=%s err=%s",
                    dict(elem.attrib),
                    err,
                )

        for group_elem in root.findall(".//groups/group"):
            try:
                group_id_raw = group_elem.attrib.get("id")
                if not group_id_raw:
                    continue

                group_id = int(group_id_raw)
                if not 1 <= group_id <= MAX_GROUPS:
                    continue
                groups.add(group_id)

                for member in group_elem.findall("./element"):
                    member_id = member.attrib.get("id")
                    if not member_id or member_id not in elements_by_id:
                        continue

                    member_id = str(member_id)
                    element_to_groups.setdefault(member_id, set()).add(group_id)

                    if member_id in elements_by_id and elements_by_id[member_id]["group"] == 0:
                        elements_by_id[member_id]["group"] = group_id

            except Exception as err:
                LOGGER.debug(
                    "Coordinator skipping invalid group attribs=%s err=%s",
                    dict(group_elem.attrib),
                    err,
                )

        if not groups:
            groups = set(range(1, MAX_GROUPS + 1))
            LOGGER.debug(
                "Coordinator no groups in config, using fallback groups=%s",
                sorted(groups),
            )

        self.elements = list(elements_by_id.values())
        self.groups = groups
        self.element_to_groups = element_to_groups
        self.config_loaded = True

        LOGGER.debug(
            "Coordinator config loaded elements=%s groups=%s elementtogroupssample=%s",
            len(self.elements),
            sorted(self.groups),
            {k: sorted(v) for k, v in list(self.element_to_groups.items())[:10]},
        )

    async def async_load_states(
        self,
        groups: set[int],
        requested_ids: set[str] | None = None,
    ) -> dict[str, str]:
        """Read states, renewing the session once if all relevant reads fail."""
        # Capture the generation after ensuring a login, so invalidation is
        # safe even if ABB returns the same device ID on the next login.
        await self.api.async_authorize()
        generation = self.api.session_generation
        try:
            return await self._async_load_states_once(groups, requested_ids)
        except (SessionExpired, NoExpectedStates):
            LOGGER.debug("ABB Egon state reads failed; renewing session once")
            await self.api.async_invalidate_session(generation)
            await self.api.async_authorize()
            generation = self.api.session_generation
            try:
                states = await self._async_load_states_once(groups, requested_ids)
            except (SessionExpired, NoExpectedStates):
                await self.api.async_invalidate_session(generation)
                raise
            LOGGER.info("ABB Egon communication recovered after session renewal")
            return states

    async def _async_load_states_once(
        self,
        groups: set[int],
        requested_ids: set[str] | None = None,
    ) -> dict[str, str]:
        """Prefer a single covering group; fall back to a complete read."""
        # ACT buttons are stateless; do not require a value for them.
        expected = {str(element["id"]) for element in self._filtered_elements()
                    if element.get("type") in {"TEMP", "SIG", "LIGHT", "SW", "DIMM", "ROLL", "TMPSET"}}
        if requested_ids is not None:
            expected &= requested_ids

        # Group membership comes from config.html, not from state replies:
        # on some firmware an unknown group returns ALL states. Such a reply
        # must never be learned as membership of that group.
        members = {g: {eid for eid, memberships in self.element_to_groups.items()
                       if g in memberships} for g in groups & self.groups if g != 0}
        covering = [g for g, ids in members.items() if expected and expected <= ids]
        primary = 0
        if covering and (requested_ids is not None or self.selected_element_ids is not None):
            primary = min(covering, key=lambda g: (len(members[g]), g))
        LOGGER.debug("ABB Egon polling primary group=%s expected IDs=%s", primary, sorted(expected))

        states: dict[str, str] = {}
        valid_response = False
        remaining = (set(groups) | self.groups) - {0, primary}
        plan = [primary] if primary == 0 else [primary, 0]
        while plan or remaining:
            if plan:
                group = plan.pop(0)
            else:
                missing = expected - states.keys()
                group = min(remaining, key=lambda g: (
                    -sum(g in self.element_to_groups.get(e, set()) for e in missing), g))
                remaining.remove(group)
            try:
                xml = (await self.api.async_get_all_states() if group == 0
                       else await self.api.async_get_state(group))
                group_states = self.parse_state_xml(xml)
                valid_response = True
                states.update(group_states)
                LOGGER.debug("ABB Egon group %s: %s states, missing IDs=%s",
                             group, len(group_states), sorted(expected - states.keys()))
                if expected <= states.keys():
                    break
            except (InvalidAuth, SessionExpired, ConnectionLost):
                raise
            except Exception as err:
                LOGGER.debug("ABB Egon group %s failed: %s", group, type(err).__name__)

        # Preserve partial-state handling from 0.1.3. Missing states are not
        # fabricated; a complete loss still triggers bounded session renewal.
        if not valid_response or (expected and not expected.intersection(states)):
            raise NoExpectedStates("ABB Egon returned no states for expected elements")
        LOGGER.debug("ABB Egon merged states=%s missing IDs=%s",
                     len(states), sorted(expected - states.keys()))
        if self.selected_element_ids is not None:
            states = {key: value for key, value in states.items()
                      if key in self.selected_element_ids}
        return states

    def parse_state_xml(self, xml_text: str) -> dict[str, str]:
        root = ET.fromstring(xml_text)
        states: dict[str, str] = {}

        for elem in root.iter():
            attrib = {str(key).lower(): value for key, value in elem.attrib.items()}

            element_id = (
                attrib.get("id")
                or attrib.get("elementid")
                or attrib.get("element_id")
            )

            value = (
                attrib.get("value")
                or attrib.get("current")
                or attrib.get("state")
                or attrib.get("val")
            )

            if value is None and elem.text:
                text = elem.text.strip()
                if text:
                    value = text

            if element_id is None:
                continue

            if value in (None, ""):
                continue

            states[str(element_id).strip()] = str(value).strip()

        LOGGER.debug(
            "Coordinator parsestatexml parsedcount=%s sample=%s",
            len(states),
            list(states.items())[:10],
        )
        return states

    async def async_refresh_element(self, element_id: str) -> bool:
        """Read a fresh state after an action, without resetting the poll timer.

        Only publish the requested element. An unrelated optimistic command or
        sensor must not be changed by this partial read. A failed read does not
        certify the previous cached value or mark the entire hub recovered.
        """
        element_id = str(element_id)
        async with self._state_read_lock:
            groups = self.element_to_groups.get(element_id, set())
            LOGGER.debug("Coordinator refreshelement id=%s groups=%s",
                         element_id, sorted(groups))
            try:
                partial = await self.async_load_states(
                    groups, requested_ids={element_id}
                )
                if element_id not in partial:
                    raise NoExpectedStates("ABB Egon returned no state for requested element")
                value = partial[element_id]
            except InvalidAuth:
                self._publish_element_state(element_id, None)
                raise
            except Exception as err:
                LOGGER.debug("Coordinator refreshelement failed id=%s err=%s",
                             element_id, type(err).__name__)
                self._publish_element_state(element_id, None)
                return False
            self._publish_element_state(element_id, value)
            LOGGER.debug("Coordinator refreshelement success id=%s", element_id)
            return True

    def _publish_element_state(self, element_id: str, value: str | None) -> None:
        current = dict(self.data or {})
        states = dict(current.get("states", {}))
        if value is None:
            states.pop(element_id, None)
        else:
            states[element_id] = value
        self.data = {**current, "elements": current.get("elements", self._filtered_elements()),
                     "states": states}
        # Unlike async_set_updated_data(), this does not reschedule regular
        # polling or mark an unavailable hub as globally recovered.
        self.async_update_listeners()

    async def async_reload_config(self) -> None:
        LOGGER.debug("Coordinator reloadconfig requested")
        self.config_loaded = False
        self.elements = []
        self.groups = set()
        self.element_to_groups = {}
        await self.async_request_refresh()
