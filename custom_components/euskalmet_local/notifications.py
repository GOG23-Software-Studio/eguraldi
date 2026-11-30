"""Opt-in local HA events, persisted before emission; no remote recipient here."""

import asyncio
import hashlib
import json
import logging
from datetime import timedelta

import voluptuous as vol
from homeassistant.core import SupportsResponse, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .notification_model import RANK, candidates, daily_message, warning_message

EVENT = f"{DOMAIN}_official_alert"
_LOGGER = logging.getLogger(__name__)


class OfficialAlertMonitor:
    def __init__(self, hass, entry, coordinator):
        self.hass, self.entry, self.coordinator = hass, entry, coordinator
        self.store = Store(hass, 1, f"{DOMAIN}.official_alerts.{entry.entry_id}")
        self.scope = hashlib.sha256(
            json.dumps(
                [
                    entry.data.get("locality_id"),
                    entry.data.get("locality"),
                    entry.data.get("latitude"),
                    entry.data.get("longitude"),
                    coordinator.api.alert_zone,
                ]
            ).encode()
        ).hexdigest()
        self.seen = {}
        self.lock = asyncio.Lock()
        self.stopping = False

    async def async_initialize(self):
        try:
            saved = await self.store.async_load() or {}
        except Exception:
            self.stopping = True
            _LOGGER.exception("Cannot load official alert state; monitor stopped")
            return
        if (
            isinstance(saved, dict)
            and saved.get("scope") == self.scope
            and isinstance(saved.get("seen"), dict)
        ):
            self.seen = saved["seen"]

    @callback
    def async_start(self):
        @callback
        def updated(*args):
            if not self.stopping and self.hass.is_running:
                self.hass.async_create_task(self.async_process())

        self.entry.async_on_unload(self.coordinator.async_add_listener(updated))
        self.entry.async_on_unload(
            async_track_time_interval(self.hass, updated, timedelta(minutes=1))
        )
        self.entry.async_on_unload(self.async_stop)
        self.entry.async_on_unload(async_at_started(self.hass, updated))

    @callback
    def async_stop(self):
        self.stopping = True

    async def async_process(self):
        async with self.lock:
            if self.stopping or not self.entry.options.get(
                "official_alerts_enabled", False
            ):
                return
            now = dt_util.utcnow()
            seen = {
                key: dict(value)
                for key, value in self.seen.items()
                if isinstance(value, dict)
                and isinstance(value.get("expires"), (int, float))
                and value["expires"] > now.timestamp()
            }
            pending = []
            for item in candidates(
                self.coordinator, self.coordinator.api.alert_zone, now
            ):
                old = seen.get(item["key"], {})
                rank = RANK[item["level"]]
                previous = old.get("rank", 0)
                if old.get(item["phase"]) and rank <= previous:
                    continue
                reason = (
                    "worsened"
                    if rank > previous and previous
                    else (
                        "started"
                        if item["phase"] == "active" and old.get("upcoming")
                        else "new"
                    )
                )
                seen[item["key"]] = {
                    **old,
                    "rank": max(rank, previous),
                    item["phase"]: True,
                    "expires": item["expires"],
                }
                locality = self.entry.data.get("locality", self.entry.title)
                pending.append(
                    {
                        "entry_id": self.entry.entry_id,
                        "locality": locality,
                        **{
                            key: item[key]
                            for key in (
                                "key",
                                "level",
                                "cause",
                                "zone",
                                "starts_at",
                                "ends_at",
                                "phase",
                            )
                        },
                        "reason": reason,
                        "messages": {
                            lang: warning_message(item, locality, lang)
                            for lang in ("es", "eu")
                        },
                    }
                )
            if not pending:
                return
            # Bound local state. Never emit what cannot be recorded for deduplication.
            seen = dict(
                sorted(seen.items(), key=lambda x: x[1]["expires"], reverse=True)[:512]
            )
            try:
                await self.store.async_save({"scope": self.scope, "seen": seen})
            except Exception:
                _LOGGER.exception(
                    "Cannot persist official alert deduplication; no events emitted"
                )
                return
            self.seen = seen
            for event in pending:
                if not self.stopping and event["key"] in seen:
                    self.hass.bus.async_fire(EVENT, event)


@callback
def async_register_notification_summary(hass):
    async def summary(call):
        entry = hass.config_entries.async_get_entry(call.data["entry_id"])
        coordinator = (
            hass.data.get(DOMAIN, {}).get("coordinators", {}).get(call.data["entry_id"])
        )
        if entry is None or entry.domain != DOMAIN or coordinator is None:
            raise HomeAssistantError("Select a loaded Eguraldi locality")
        now = dt_util.utcnow()
        result = daily_message(
            coordinator,
            entry.data.get("locality", entry.title),
            call.data["sections"],
            call.data["language"],
            now,
            call.data["format"],
        )
        result["telegram_message"] = daily_message(
            coordinator,
            entry.data.get("locality", entry.title),
            call.data["sections"],
            call.data["language"],
            now,
            "telegram_html",
        )["message"]
        return result

    hass.services.async_register(
        DOMAIN,
        "notification_summary",
        summary,
        schema=vol.Schema(
            {
                vol.Required("entry_id"): str,
                vol.Optional("language", default="es"): vol.In(("es", "eu")),
                vol.Optional("format", default="visual"): vol.In(
                    ("plain", "visual", "telegram_html")
                ),
                vol.Optional("sections", default=["current", "today", "alerts"]): [
                    vol.In(("current", "today", "alerts"))
                ],
            }
        ),
        supports_response=SupportsResponse.ONLY,
    )
