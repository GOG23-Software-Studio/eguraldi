"""Messages, restart-safe deduplication and real HA blueprint execution."""

import asyncio
import inspect
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("homeassistant")
from homeassistant.util import dt as dt_util  # noqa: E402

from custom_components.euskalmet_local import notifications  # noqa: E402
from custom_components.euskalmet_local.notification_model import (  # noqa: E402
    candidates,
    daily_message,
    warning_message,
)

NOW = datetime(2026, 11, 30, 9, 0, tzinfo=UTC)
ROOT = Path(__file__).resolve().parents[1]


def warning(**changes):
    return {
        "cause": "HEAVY_PRECIPITATIONS",
        "zone": "BIZKAIA_INTERIOR",
        "severity": "ORANGE",
        "starts_at": (NOW - timedelta(hours=1)).isoformat(),
        "ends_at": (NOW + timedelta(hours=3)).isoformat(),
        "description": "<b>Comunicado oficial</b>",
        **changes,
    }


def coordinator(items=None):
    return SimpleNamespace(
        api=SimpleNamespace(alert_zone="BIZKAIA_INTERIOR"),
        alerts_updated=NOW,
        _failed_endpoints=set(),
        daily_forecast_updated=NOW,
        data={
            "alerts": {"complete": True, "alerts": items or []},
            "current": {"temperature": {"value": 12, "observed_at": NOW.isoformat()}},
            "forecast_daily": [
                {
                    "date": NOW.date().isoformat(),
                    "temperatureRange": {"min": 0, "max": 14},
                }
            ],
        },
    )


class MemoryStore:
    value = None

    async def async_load(self):
        return deepcopy(self.value)

    async def async_save(self, value):
        self.value = deepcopy(value)


def monitor(monkeypatch, coord, store=None, enabled=True, locality="Ortuella"):
    store = store or MemoryStore()
    events = []
    monkeypatch.setattr(notifications, "Store", lambda *args: store)
    monkeypatch.setattr(dt_util, "utcnow", lambda: NOW)
    monkeypatch.setattr(dt_util, "now", lambda: dt_util.as_local(NOW))
    hass = SimpleNamespace(
        bus=SimpleNamespace(async_fire=lambda name, data: events.append(data))
    )
    entry = SimpleNamespace(
        entry_id="one",
        title="Eguraldi",
        data={"locality": locality},
        options={"official_alerts_enabled": enabled},
    )
    return notifications.OfficialAlertMonitor(hass, entry, coord), events, store


def test_warnings_require_fresh_complete_local_explicit_data():
    source = coordinator(
        [
            warning(),
            warning(severity=None),
            warning(zone="OTHER"),
            warning(ends_at=NOW.isoformat()),
            warning(starts_at=None),
            warning(starts_at=(NOW + timedelta(days=3)).isoformat()),
        ]
    )
    assert len(candidates(source, "BIZKAIA_INTERIOR", NOW)) == 1
    message = warning_message(
        candidates(source, "BIZKAIA_INTERIOR", NOW)[0], "Ortuella"
    )
    assert "naranja en vigor" in message["message"]
    assert "<b>" not in message["message"]
    assert "Ortuella" in message["title"] and "Vigencia" in message["message"]
    source.data["alerts"]["complete"] = False
    assert not candidates(source, "BIZKAIA_INTERIOR", NOW)


def test_explicit_phenomenon_level_takes_priority_over_document_maximum():
    source = coordinator([warning(level="yellow", severity="ORANGE")])
    assert candidates(source, "BIZKAIA_INTERIOR", NOW)[0]["level"] == "yellow"
    source.data["alerts"]["complete"] = True
    source.alerts_updated = NOW - timedelta(minutes=46)
    assert not candidates(source, "BIZKAIA_INTERIOR", NOW)


def test_notification_candidates_accept_the_actual_api_output():
    from unittest.mock import AsyncMock

    from custom_components.euskalmet_local.api import EuskalmetAPI

    async def scenario():
        api = EuskalmetAPI(
            session=None,
            email="test@example.invalid",
            private_key="TEST_ONLY",
            alert_zone="BIZKAIA_INTERIOR",
        )
        api._request = AsyncMock(
            side_effect=[
                [{"key": "euskalmet/alerts/today"}],
                {
                    "severity": "ORANGE",
                    "zoneId": api.alert_zone,
                    "for": "2026-11-30T12:00:00+01:00",
                    "items": [
                        {
                            "cause": "PERSISTENT_PRECIPITATIONS",
                            "descriptionByLang": {
                                "SPANISH": (
                                    "Alerta Naranja por precipitaciones persistentes "
                                    "desde las 09 hasta las 24 hora local. "
                                    "Lluvia persistente."
                                ),
                                "BASQUE": "Abisu laranja euri iraunkorragatik.",
                            },
                        }
                    ],
                },
            ]
        )
        source = coordinator()
        source.data["alerts"] = await api.get_alerts()
        result = candidates(source, api.alert_zone, NOW)
        assert len(result) == 1 and result[0]["level"] == "orange"
        assert result[0]["phase"] == "active"
        assert (
            "euri iraunkorragatik"
            in warning_message(result[0], "Ortuella", "eu")["message"]
        )

    asyncio.run(scenario())


def test_monitor_waits_for_ha_start_and_unregisters_callbacks(monkeypatch):
    async def scenario():
        item, events, _ = monitor(monkeypatch, coordinator([warning()]))
        await item.async_initialize()
        callbacks, removals = {}, []
        item.hass.is_running = False
        tasks = []
        item.hass.async_create_task = lambda coro: tasks.append(
            asyncio.create_task(coro)
        )
        item.entry.async_on_unload = lambda remove: removals.append(remove)
        item.coordinator.async_add_listener = lambda cb: (
            callbacks.setdefault("updated", cb) and (lambda: None)
        )
        monkeypatch.setattr(
            notifications,
            "async_track_time_interval",
            lambda hass, cb, interval: lambda: None,
        )
        monkeypatch.setattr(
            notifications,
            "async_at_started",
            lambda hass, cb: callbacks.setdefault("started", cb) and (lambda: None),
        )
        item.async_start()
        callbacks["updated"]()
        assert not tasks and not events
        item.hass.is_running = True
        callbacks["started"]()
        await asyncio.gather(*tasks)
        assert len(events) == 1
        for remove in removals:
            remove()
        callbacks["updated"]()
        assert item.stopping and len(tasks) == 1

    asyncio.run(scenario())


def test_monitor_deduplicates_across_updates_restart_and_severity_flaps(monkeypatch):
    async def scenario():
        source = coordinator([warning(severity="YELLOW"), warning(severity="ORANGE")])
        first, events, store = monitor(monkeypatch, source)
        await first.async_initialize()
        await asyncio.gather(first.async_process(), first.async_process())
        assert len(events) == 1 and events[0]["level"] == "orange"
        second, restarted, _ = monitor(monkeypatch, source, store)
        await second.async_initialize()
        await second.async_process()
        assert not restarted
        source.data["alerts"]["alerts"] = [warning(severity="RED")]
        await second.async_process()
        assert restarted[-1]["reason"] == "worsened"
        source.data["alerts"]["alerts"] = [warning(severity="YELLOW")]
        await second.async_process()
        source.data["alerts"]["alerts"] = [warning(severity="RED")]
        await second.async_process()
        assert len(restarted) == 1
        assert "gorria" in restarted[0]["messages"]["eu"]["message"]
        changed, other, _ = monitor(monkeypatch, source, store, locality="Bilbao")
        await changed.async_initialize()
        await changed.async_process()
        assert other[0]["locality"] == "Bilbao"

    asyncio.run(scenario())


def test_disabled_stopped_and_failed_persistence_never_emit(monkeypatch):
    async def scenario():
        class FailedStore(MemoryStore):
            async def async_save(self, value):
                raise OSError("test storage failure")

        for enabled, stopped, store in [
            (False, False, MemoryStore()),
            (True, True, MemoryStore()),
            (True, False, FailedStore()),
        ]:
            item, events, _ = monitor(
                monkeypatch, coordinator([warning()]), store, enabled
            )
            await item.async_initialize()
            item.stopping = stopped
            await item.async_process()
            assert not events and not item.seen

    asyncio.run(scenario())


def test_announced_warning_emits_separate_start_phase_without_duplicate_new(
    monkeypatch,
):
    async def scenario():
        start = NOW + timedelta(minutes=5)
        source = coordinator([warning(starts_at=start.isoformat())])
        item, events, _ = monitor(monkeypatch, source)
        await item.async_initialize()
        await item.async_process()
        assert events[0]["phase"] == "upcoming" and events[0]["reason"] == "new"
        monkeypatch.setattr(dt_util, "utcnow", lambda: start + timedelta(seconds=1))
        await item.async_process()
        await item.async_process()
        assert len(events) == 2 and events[1]["reason"] == "started"

    asyncio.run(scenario())


def test_summary_never_invents_current_data_probability_or_all_clear():
    source = coordinator()
    result = daily_message(
        source, "Ortuella", ["current", "today", "alerts"], "es", NOW
    )
    assert "Temperatura: 12,0 °C" in result["message"]
    assert "Mínima: 0,0 °C" in result["message"]
    assert "Sin avisos" in result["message"]
    source.alerts_updated = NOW - timedelta(hours=1)
    source.daily_forecast_updated = NOW - timedelta(hours=7)
    source.data["current"]["temperature"]["stale"] = True
    result = daily_message(
        source, "Ortuella", ["current", "today", "alerts"], "es", NOW
    )
    assert "No se pueden comprobar" in result["message"]
    assert "°C" not in result["message"] and "%" not in result["message"]
    assert not daily_message(source, "Ortuella", [], "es", NOW)["available"]
    assert (
        "Ezin dira"
        in daily_message(source, "Ortuella", ["alerts"], "eu", NOW)["message"]
    )


def test_summary_keeps_many_warnings_bounded_and_labels_truncation():
    source = coordinator([warning(cause=f"CAUSE_{i}") for i in range(100)])
    result = daily_message(source, "Ortuella", ["alerts"], "es", NOW)
    assert result["available"] and len(result["message"]) <= 3500
    assert "Resumen recortado" in result["message"]


def blueprint(name, **inputs):
    from homeassistant.components.automation.config import AUTOMATION_BLUEPRINT_SCHEMA
    from homeassistant.components.blueprint.models import Blueprint, BlueprintInputs
    from homeassistant.util import yaml as yaml_util

    data = yaml_util.load_yaml(
        str(ROOT / f"blueprints/automation/eguraldi/{name}.yaml")
    )
    kwargs = {"expected_domain": "automation"}
    if "schema" in inspect.signature(Blueprint).parameters:
        kwargs["schema"] = AUTOMATION_BLUEPRINT_SCHEMA
    item = Blueprint(data, **kwargs)
    assert item.validate() is None
    chosen = BlueprintInputs(
        item,
        {
            "use_blueprint": {
                "path": "test.yaml",
                "input": {"locality": "one", **inputs},
            }
        },
    )
    return chosen.async_substitute()


def test_blueprints_execute_real_ha_filters_without_remote_messages(
    tmp_path, monkeypatch
):
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers import config_validation as cv
    from homeassistant.helpers.script import Script

    async def scenario():
        hass = HomeAssistant(str(tmp_path))
        delivered = []
        hass.bus.async_listen(
            "eguraldi_test_delivery", lambda event: delivered.append(event.data)
        )
        delivery = [
            {
                "event": "eguraldi_test_delivery",
                "event_data": {"message": "{{ eguraldi_message }}"},
            }
        ]
        source = coordinator([warning()])
        item, emitted, _ = monitor(monkeypatch, source)
        await item.async_initialize()
        await item.async_process()
        trigger = SimpleNamespace(
            platform="event", event=SimpleNamespace(data=emitted[0])
        )
        for inputs, count in [
            ({}, 0),
            ({"enabled": True}, 1),
            ({"enabled": True, "minimum_level": "red"}, 1),
            ({"enabled": True, "causes": ["SNOW"]}, 1),
            ({"enabled": True, "language": "eu"}, 2),
        ]:
            config = blueprint("official_alerts", delivery=delivery, **inputs)
            script = Script(
                hass, cv.SCRIPT_SCHEMA(config["actions"]), "Test", "automation"
            )
            await script.async_run({**config["variables"], "trigger": trigger})
            await hass.async_block_till_done()
            assert len(delivered) == count
        assert "Ortuella" in delivered[0]["message"]
        assert "Abisu laranja" in delivered[-1]["message"]
        for timing, reason, phase, count in [
            ("announced", "started", "active", 2),
            ("active", "new", "upcoming", 2),
            ("active", "started", "active", 3),
            ("announced", "worsened", "active", 4),
        ]:
            trigger.event.data.update(reason=reason, phase=phase)
            config = blueprint(
                "official_alerts", enabled=True, timing=timing, delivery=delivery
            )
            script = Script(
                hass, cv.SCRIPT_SCHEMA(config["actions"]), "Timing", "automation"
            )
            await script.async_run({**config["variables"], "trigger": trigger})
            await hass.async_block_till_done()
            assert len(delivered) == count
        assert blueprint("daily_summary")["triggers"][0]["at"] == "09:15:00"
        from custom_components.euskalmet_local.const import DOMAIN

        entry = SimpleNamespace(
            domain=DOMAIN, data={"locality": "Ortuella"}, title="Eguraldi"
        )
        hass.config_entries = SimpleNamespace(async_get_entry=lambda value: entry)
        hass.data[DOMAIN] = {"coordinators": {"one": source}}
        notifications.async_register_notification_summary(hass)
        for enabled, count in [(False, 4), (True, 5)]:
            config = blueprint(
                "daily_summary",
                enabled=enabled,
                delivery=delivery,
                format="telegram_html",
            )
            script = Script(
                hass, cv.SCRIPT_SCHEMA(config["actions"]), "Summary", "automation"
            )
            await script.async_run(config["variables"])
            await hass.async_block_till_done()
            assert len(delivered) == count
        assert "Máxima: <b>14,0 °C</b>" in delivered[-1]["message"]

    asyncio.run(scenario())


def test_visual_html_and_plain_summary_share_fresh_measurements_and_escape_text():
    source = coordinator([warning()])
    source.data["current"].update(
        {
            "temperature": {"value": 12.37, "observed_at": NOW.isoformat()},
            "humidity": {"value": 101.2, "observed_at": NOW.isoformat()},
            "wind_speed": {"value": 6.72, "observed_at": NOW.isoformat()},
        }
    )
    source.data["forecast_daily"][0]["weather"] = {"id": "00"}
    for format in ("visual", "plain", "telegram_html"):
        result = daily_message(
            source,
            "Ortuella & <test>",
            ["current", "today", "alerts"],
            "es",
            NOW,
            format,
        )
        assert "12,4 °C" in result["message"]
        assert "Humedad: 101,2 %" in result["message"]
        assert "Viento: 6,7 km/h" in result["message"]
        assert "Lunes 30 de noviembre" in result["message"]
        assert "Soleado" in result["message"]
        assert "Hoy:" not in result["message"]
        assert "estación" not in result["message"]
        if format == "telegram_html":
            assert "<b>12,4 °C</b>" in result["message"]
            assert "Ortuella &amp;" in result["message"]
            assert "<test>" not in result["message"]
        elif format == "plain":
            assert "🌡" not in result["message"] and "<b>" not in result["message"]
        else:
            assert "🌡" in result["message"] and "<b>" not in result["message"]
    source.data["current"]["humidity"]["observed_at"] = (
        NOW - timedelta(hours=1)
    ).isoformat()
    source.data["current"]["wind_speed"]["stale"] = True
    result = daily_message(source, "Ortuella", ["current"], "eu", NOW)
    assert "Tenperatura: 12,4 °C" in result["message"]
    assert "Hezetasuna:" not in result["message"] and "Haizea:" not in result["message"]


def test_laundry_blueprint_event_and_delivery_require_the_current_session(
    tmp_path, monkeypatch
):
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers import config_validation as cv
    from homeassistant.helpers.script import Script

    from custom_components.euskalmet_local import laundry

    async def scenario():
        hass = HomeAssistant(str(tmp_path))
        monkeypatch.setattr(dt_util, "utcnow", lambda: NOW)
        monkeypatch.setattr(dt_util, "now", lambda: dt_util.as_local(NOW))
        monkeypatch.setattr(
            laundry.er,
            "async_get",
            lambda hass: SimpleNamespace(
                async_get_entity_id=lambda *args: "switch.laundry_test"
            ),
        )
        source = coordinator()
        source.hourly_forecast_updated = NOW
        source.data["forecast_hourly"] = {
            "at": NOW.isoformat(),
            "for": NOW.isoformat(),
            "trends": {
                "set": [
                    {
                        "range": "[09:00..10:00)",
                        "precipitation": {"value": 1},
                        "windspeed": {"value": 0},
                    }
                ]
            },
        }
        entry = SimpleNamespace(
            entry_id="one",
            title="Eguraldi",
            data={"locality": "Ortuella"},
            options={"laundry_enabled": True, "laundry_target": "blueprint"},
            runtime_data=source,
            async_on_unload=lambda callback: None,
        )
        events, delivered = [], []
        hass.bus.async_listen(
            laundry.EVENT_LAUNDRY, lambda event: events.append(event.data)
        )
        hass.bus.async_listen(
            "eguraldi_test_delivery", lambda event: delivered.append(event.data)
        )
        monitor = laundry.LaundryCoordinator(hass, entry)
        await monitor.async_initialize()
        await monitor.async_set_active(True)
        await hass.async_block_till_done()
        assert len(events) == 1 and events[0]["risks"] == ["rain"]
        assert monitor.status == "event_emitted"
        restarted = laundry.LaundryCoordinator(hass, entry)
        await restarted.async_initialize()
        await restarted.async_refresh()
        await hass.async_block_till_done()
        assert len(events) == 1
        config = blueprint(
            "laundry_alerts",
            enabled=True,
            delivery=[
                {
                    "event": "eguraldi_test_delivery",
                    "event_data": {"message": "{{ eguraldi_message }}"},
                }
            ],
        )
        trigger = SimpleNamespace(
            platform="event", event=SimpleNamespace(data=events[0])
        )
        for state, started, count in [
            ("off", NOW.isoformat(), 0),
            ("on", "different-session", 0),
            ("on", NOW.isoformat(), 1),
        ]:
            hass.states.async_set(
                "switch.laundry_test",
                state,
                {"alerts_enabled": True, "session_started": started},
            )
            script = Script(
                hass, cv.SCRIPT_SCHEMA(config["actions"]), "Laundry", "automation"
            )
            await script.async_run({**config["variables"], "trigger": trigger})
            await hass.async_block_till_done()
            assert len(delivered) == count
        assert "Se espera lluvia próximamente en Ortuella" in delivered[0]["message"]
        for enabled, language, expires, count in [
            (False, "es", NOW + timedelta(minutes=5), 1),
            (True, "es", NOW - timedelta(seconds=1), 1),
            (True, "eu", NOW + timedelta(minutes=5), 2),
        ]:
            trigger.event.data["expires_at"] = expires.isoformat()
            config = blueprint(
                "laundry_alerts",
                enabled=enabled,
                language=language,
                delivery=[
                    {
                        "event": "eguraldi_test_delivery",
                        "event_data": {"message": "{{ eguraldi_message }}"},
                    }
                ],
            )
            script = Script(
                hass,
                cv.SCRIPT_SCHEMA(config["actions"]),
                "Laundry filters",
                "automation",
            )
            await script.async_run({**config["variables"], "trigger": trigger})
            await hass.async_block_till_done()
            assert len(delivered) == count
        assert "Laster euria" in delivered[-1]["message"]
        await monitor.async_shutdown()
        await restarted.async_shutdown()

    asyncio.run(scenario())


def test_direct_channels_prepare_messages_and_isolate_delivery_errors(
    tmp_path, monkeypatch
):
    from homeassistant.core import HomeAssistant
    from homeassistant.exceptions import HomeAssistantError
    from homeassistant.helpers import config_validation as cv
    from homeassistant.helpers.script import Script

    from custom_components.euskalmet_local.const import DOMAIN

    async def scenario():
        hass = HomeAssistant(str(tmp_path))
        monkeypatch.setattr(dt_util, "utcnow", lambda: NOW)
        monkeypatch.setattr(dt_util, "now", lambda: dt_util.as_local(NOW))
        source = coordinator()
        entry = SimpleNamespace(
            domain=DOMAIN, data={"locality": "Ortuella"}, title="Eguraldi"
        )
        hass.config_entries = SimpleNamespace(async_get_entry=lambda value: entry)
        hass.data[DOMAIN] = {"coordinators": {"one": source}}
        notifications.async_register_notification_summary(hass)
        calls = []

        async def record(call):
            calls.append((call.domain, dict(call.data)))
            if "notify.mobile_bad" in call.data.get("entity_id", []):
                raise HomeAssistantError("simulated destination failure")

        for domain, service in [
            ("telegram_bot", "send_message"),
            ("notify", "send_message"),
            ("persistent_notification", "create"),
        ]:
            hass.services.async_register(domain, service, record)
        inputs = {
            "enabled": True,
            "telegram_enabled": True,
            "telegram_chat": "notify.telegram_test",
            "telegram_topic": "20",
            "ha_enabled": True,
            "mobile_enabled": True,
            "mobile_targets": ["notify.mobile_bad", "notify.mobile_good"],
            "alexa_enabled": True,
            "alexa_targets": ["notify.alexa_test"],
            "other_notify_enabled": True,
            "other_notify_targets": [
                "notify.other_test",
                "notify.other_test",
                "notify.telegram_test",
                "notify.mobile_good",
            ],
            "format": "telegram_html",
        }

        async def run(**patch):
            config = blueprint("daily_summary", **{**inputs, **patch})
            script = Script(
                hass,
                cv.SCRIPT_SCHEMA(config["actions"]),
                "Direct channels",
                "automation",
            )
            await script.async_run(config["variables"])
            await hass.async_block_till_done()

        await run(enabled=False)
        assert not calls
        await run()
        telegram = [data for domain, data in calls if domain == "telegram_bot"]
        assert len(telegram) == 1 and telegram[0]["message_thread_id"] == 20
        assert telegram[0]["parse_mode"] == "html" and "<b>" in telegram[0]["message"]
        others = [data for domain, data in calls if domain == "notify"]
        assert len(others) == 4  # bad mobile, good mobile, Alexa, other (deduplicated).
        assert all("<b>" not in data["message"] for data in others)
        voice = next(
            data["message"]
            for data in others
            if "notify.alexa_test" in data["entity_id"]
        )
        assert "🌦" not in voice and "Temperatura" in voice
        calls.clear()
        await run(telegram_topic="")
        assert "message_thread_id" not in next(
            data for domain, data in calls if domain == "telegram_bot"
        )
        calls.clear()
        await run(telegram_topic="invalid")
        assert not any(domain == "telegram_bot" for domain, data in calls)
        assert any(
            "notify.other_test" in data.get("entity_id", []) for domain, data in calls
        )

    asyncio.run(scenario())
