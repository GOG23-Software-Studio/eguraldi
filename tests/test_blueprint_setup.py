"""Bundle installation through HA's blueprint manager, without outbound delivery."""

import asyncio
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

pytest.importorskip("homeassistant")
from homeassistant.components.automation.helpers import async_get_blueprints  # noqa: E402
from homeassistant.core import HomeAssistant  # noqa: E402

from custom_components.euskalmet_local import blueprint_setup as setup  # noqa: E402


def test_bundles_match_public_import_files():
    root = Path(__file__).resolve().parents[1]
    for name in setup.NAMES:
        public = root / f"blueprints/automation/eguraldi/{name}.yaml"
        assert public.read_bytes() == (setup.BUNDLED / f"{name}.yaml").read_bytes()


def test_install_reuses_imports_preserves_edits_and_never_creates_automations(tmp_path):
    async def scenario():
        hass = HomeAssistant(str(tmp_path))
        manager = async_get_blueprints(hass)
        # Previously imported under GitHub's default folder; customized name stays.
        imported = await hass.async_add_executor_job(setup._load, "daily_summary")
        imported.data["blueprint"]["name"] = "My customized summary"
        await manager.async_add_blueprint(
            imported, "GOG23-Software-Studio/daily_summary.yaml"
        )
        paths, created = await setup.async_ensure_blueprints(hass)
        assert created
        assert paths["daily_summary"] == "GOG23-Software-Studio/daily_summary.yaml"
        assert paths["official_alerts"] == "eguraldi/official_alerts.yaml"
        again = await asyncio.gather(
            setup.async_ensure_blueprints(hass), setup.async_ensure_blueprints(hass)
        )
        assert all(not result[1] for result in again)
        loaded = {
            path.replace("\\", "/"): item
            for path, item in (await manager.async_get_blueprints()).items()
        }
        assert len(loaded) == 2
        assert loaded[paths["daily_summary"]].name == "My customized summary"
        assert not (tmp_path / "automations.yaml").exists()
        assert not hass.services.has_service("telegram_bot", "send_message")

    asyncio.run(scenario())


def test_occupied_path_is_never_overwritten(tmp_path):
    async def scenario():
        hass = HomeAssistant(str(tmp_path))
        folder = tmp_path / "blueprints/automation/eguraldi"
        folder.mkdir(parents=True)
        occupied = folder / "official_alerts.yaml"
        occupied.write_text("this is a user's invalid file", encoding="utf-8")
        paths, created = await setup.async_ensure_blueprints(hass)
        assert created and paths["official_alerts"] == "eguraldi/official_alerts_1.yaml"
        assert occupied.read_text(encoding="utf-8") == "this is a user's invalid file"
        assert not (await setup.async_ensure_blueprints(hass))[1]

    asyncio.run(scenario())


def test_setup_guide_is_once_and_opt_out_is_respected(tmp_path, monkeypatch):
    async def scenario():
        hass = HomeAssistant(str(tmp_path))
        notify = Mock()
        monkeypatch.setattr(setup.persistent_notification, "async_create", notify)
        entry = SimpleNamespace(
            entry_id="one",
            data={"locality": "Ortuella", "notification_setup_pending": True},
        )

        def update(entry, data):
            entry.data = data

        hass.config_entries = SimpleNamespace(async_update_entry=update)
        await setup.async_prepare_notification_setup(hass, entry)
        assert notify.call_count == 1
        assert "notification_setup_pending" not in entry.data
        assert "Planos" in notify.call_args.args[1]
        await setup.async_prepare_notification_setup(hass, entry)
        assert notify.call_count == 1
        entry.data["notification_setup_pending"] = False
        await setup.async_prepare_notification_setup(hass, entry)
        assert notify.call_count == 1
        entry.data["notification_setup_pending"] = True
        await setup.async_prepare_notification_setup(hass, entry)
        assert notify.call_count == 2  # A newly configured locality can opt in.

    asyncio.run(scenario())


def test_install_failure_does_not_block_weather_or_clear_pending_guide(monkeypatch):
    async def fail(hass):
        raise OSError("test read-only config")

    async def scenario():
        entry = SimpleNamespace(data={"notification_setup_pending": True})
        notify = Mock()
        monkeypatch.setattr(setup, "async_ensure_blueprints", fail)
        monkeypatch.setattr(setup.persistent_notification, "async_create", notify)
        await setup.async_prepare_notification_setup(None, entry)
        assert not notify.called
        assert entry.data["notification_setup_pending"] is True

    asyncio.run(scenario())
