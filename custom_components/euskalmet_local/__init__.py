from __future__ import annotations

import logging
from pathlib import Path

from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_CORE_CONFIG_UPDATE, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.typing import ConfigType
from homeassistant.util import dt as dt_util

from .api import EuskalmetAPI, EuskalmetAPIError
from .blueprint_setup import async_prepare_notification_setup
from .const import DOMAIN
from .coordinator import EuskalmetCoordinator
from .dashboard import EVENT_LOCATIONS_UPDATED, register_dashboard
from .entity import device_info
from .history_websocket import async_register_history_websocket
from .home_location import home_entry_data, resolve_home
from .radar_websocket import async_register_websocket_commands

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.CAMERA,
    Platform.SENSOR,
    Platform.WEATHER,
    Platform.SWITCH,
]

FRONTEND_URL = "/euskalmet_local_static"
_LOGGER = logging.getLogger(__name__)

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def _async_register_frontend(hass: HomeAssistant) -> None:
    """Publicar los recursos frontend opcionales sin cargarlos globalmente."""

    domain_data = hass.data.setdefault(DOMAIN, {})

    if domain_data.get("frontend_registered"):
        return

    frontend_path = Path(__file__).parent / "frontend"

    await hass.http.async_register_static_paths(
        [
            StaticPathConfig(
                FRONTEND_URL,
                str(frontend_path),
                False,
            )
        ]
    )
    async_register_websocket_commands(hass)
    async_register_history_websocket(hass)
    register_dashboard(hass)

    domain_data["frontend_registered"] = True


async def async_setup(
    hass: HomeAssistant,
    config: ConfigType,
) -> bool:
    """Inicializar los recursos globales de la integración."""

    await _async_register_frontend(hass)
    return True


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
) -> bool:
    """Configurar Euskalmet desde una entrada de configuración."""

    await _async_register_frontend(hass)
    await async_prepare_notification_setup(hass, entry)
    if entry.data.get("location_source") == "home_assistant" and (
        entry.data.get("latitude"),
        entry.data.get("longitude"),
    ) != (hass.config.latitude, hass.config.longitude):
        api = EuskalmetAPI(
            session=async_get_clientsession(hass),
            email=entry.data["email"],
            private_key=entry.data["private_key"],
            time_zone=dt_util.get_default_time_zone(),
        )
        try:
            place, ranked, forecast = await resolve_home(hass, api)
        except (EuskalmetAPIError, OSError, ValueError) as err:
            raise ConfigEntryNotReady(
                "No se pudo actualizar la ubicación de HA; "
                "revisa la ubicación o elige otra localidad"
            ) from err
        if entry.data.get("location_source") == "home_assistant":
            hass.config_entries.async_update_entry(
                entry,
                data=home_entry_data(entry.data, place, ranked, forecast),
                title=f"Eguraldi · {place['name']}",
            )
    coordinator = EuskalmetCoordinator(
        hass=hass,
        config_entry=entry,
        email=entry.data["email"],
        private_key=entry.data["private_key"],
        region=entry.data.get("region", "01"),
        zone=entry.data.get("zone", "01"),
        location=entry.data.get("location", "VITORIA-GASTEIZ"),
        station_id=entry.data.get("station_id", "C016"),
        station_name=entry.data.get("station_name", "Arkauti"),
        alert_zone=entry.data.get("alert_zone", "TRANSITION"),
        latitude=float(entry.data.get("latitude", hass.config.latitude)),
        longitude=float(entry.data.get("longitude", hass.config.longitude)),
    )
    coordinator.config_entry_id = entry.entry_id

    await coordinator.async_config_entry_first_refresh()

    # Registrar primero la estación para que los dispositivos secundarios
    # (resúmenes, polen, mar) puedan enlazarse con ``via_device_id``.
    station_device = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id,
        **device_info(coordinator.api.station_id, coordinator.api.station_name),
    )
    coordinator.device_id = station_device.id

    hass.data[DOMAIN].setdefault("coordinators", {})[entry.entry_id] = coordinator

    entry.runtime_data = coordinator
    if entry.options.get("official_alerts_enabled", False):
        from .notifications import OfficialAlertMonitor

        monitor = OfficialAlertMonitor(hass, entry, coordinator)
        await monitor.async_initialize()
        monitor.async_start()
    from .laundry import LaundryCoordinator

    laundry = LaundryCoordinator(hass, entry)
    await laundry.async_initialize()
    hass.data[DOMAIN].setdefault("laundry", {})[entry.entry_id] = laundry
    if entry.options.get("microclimate_enabled"):
        from .microclimate import MicroclimateCoordinator

        microclimate = MicroclimateCoordinator(hass, entry)
        await microclimate.async_initialize()
        hass.data[DOMAIN].setdefault("microclimates", {})[entry.entry_id] = microclimate
    entry.async_on_unload(entry.add_update_listener(_async_update_options))

    await hass.config_entries.async_forward_entry_setups(
        entry,
        PLATFORMS,
    )

    entry.async_on_unload(laundry.async_add_listener(lambda: None))
    await laundry.async_refresh()

    microclimate = hass.data[DOMAIN].get("microclimates", {}).get(entry.entry_id)
    if microclimate:
        microclimate.async_start()
        await microclimate.async_refresh()

    if entry.data.get("location_source") == "home_assistant":

        async def home_config_changed(event):
            if (entry.data.get("latitude"), entry.data.get("longitude")) != (
                hass.config.latitude,
                hass.config.longitude,
            ):
                await hass.config_entries.async_reload(entry.entry_id)

        entry.async_on_unload(
            hass.bus.async_listen(EVENT_CORE_CONFIG_UPDATE, home_config_changed)
        )

    hass.bus.async_fire(EVENT_LOCATIONS_UPDATED, {"entry_id": entry.entry_id})
    return True


async def async_migrate_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
) -> bool:
    """Autodetectar la ubicación de entradas creadas antes de 2.5.0."""

    if entry.version >= 2:
        return True

    api = EuskalmetAPI(
        session=async_get_clientsession(hass),
        email=entry.data["email"],
        private_key=entry.data["private_key"],
        time_zone=dt_util.get_default_time_zone(),
    )

    try:
        detected = await api.discover_configuration(
            float(hass.config.latitude),
            float(hass.config.longitude),
        )
    except (EuskalmetAPIError, TypeError, ValueError) as err:
        _LOGGER.error(
            "No se pudo migrar la ubicación de Euskalmet: %s",
            err,
        )
        return False

    hass.config_entries.async_update_entry(
        entry,
        data={
            **entry.data,
            **detected,
            "latitude": hass.config.latitude,
            "longitude": hass.config.longitude,
        },
        title=f"Euskalmet - {detected['municipality']}",
        version=2,
    )
    return True


async def async_unload_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
) -> bool:
    """Descargar las plataformas y liberar los recursos."""

    unload_ok = await hass.config_entries.async_unload_platforms(
        entry,
        PLATFORMS,
    )

    if unload_ok:
        laundry = hass.data[DOMAIN].get("laundry", {}).pop(entry.entry_id, None)
        if laundry:
            await laundry.async_shutdown()
        microclimate = (
            hass.data[DOMAIN].get("microclimates", {}).pop(entry.entry_id, None)
        )
        if microclimate:
            await microclimate.async_shutdown()
        hass.data[DOMAIN].get("coordinators", {}).pop(
            entry.entry_id,
            None,
        )
        await entry.runtime_data.async_shutdown()

    return unload_ok


async def _async_update_options(hass, entry):
    await hass.config_entries.async_reload(entry.entry_id)
