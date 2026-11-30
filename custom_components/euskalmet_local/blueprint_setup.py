"""Install bundled, opt-in blueprints without modifying existing automations."""

import asyncio
import inspect
import logging
from pathlib import Path

from homeassistant.components import persistent_notification
from homeassistant.components.automation.config import AUTOMATION_BLUEPRINT_SCHEMA
from homeassistant.components.automation.helpers import async_get_blueprints
from homeassistant.components.blueprint import Blueprint, BlueprintException
from homeassistant.util import yaml as yaml_util

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)
NAMES = ("official_alerts", "daily_summary", "laundry_alerts")
BUNDLED = Path(__file__).parent / "blueprints"
SOURCE = (
    "https://github.com/GOG23-Software-Studio/eguraldi/"
    "blob/main/blueprints/automation/eguraldi/"
)


def _load(name):
    data = yaml_util.load_yaml(str(BUNDLED / f"{name}.yaml"))
    kwargs = {"expected_domain": "automation"}
    # HA 2026.8 supplied the default schema; later releases require it explicitly.
    if "schema" in inspect.signature(Blueprint).parameters:
        kwargs["schema"] = AUTOMATION_BLUEPRINT_SCHEMA
    return Blueprint(data, **kwargs)


async def async_ensure_blueprints(hass):
    """Reuse imported copies by source URL and never overwrite an occupied path."""
    lock = hass.data.setdefault(DOMAIN, {}).setdefault(
        "blueprint_install_lock", asyncio.Lock()
    )
    async with lock:
        manager = async_get_blueprints(hass)
        existing = {
            path.replace("\\", "/"): item
            for path, item in (await manager.async_get_blueprints()).items()
        }
        paths, created = {}, False
        for name in NAMES:
            source = SOURCE + name + ".yaml"
            match = next(
                (
                    path
                    for path, item in existing.items()
                    if isinstance(item, Blueprint)
                    and item.metadata.get("source_url") == source
                ),
                None,
            )
            if match:
                paths[name] = match
                continue
            path = f"eguraldi/{name}.yaml"
            # A user may have an unrelated or invalid file at our preferred path.
            # Keep it intact and choose a free name for the bundled template.
            suffix = 1
            while path in existing:
                path = f"eguraldi/{name}_{suffix}.yaml"
                suffix += 1
            item = await hass.async_add_executor_job(_load, name)
            await manager.async_add_blueprint(item, path, allow_override=False)
            paths[name] = path
            existing[path] = item
            created = True
        return paths, created


async def async_prepare_notification_setup(hass, entry):
    """Offer a local setup guide once; installation alone never sends messages."""
    try:
        paths, created = await async_ensure_blueprints(hass)
    except (OSError, BlueprintException):
        _LOGGER.exception("Could not install Eguraldi blueprints; import them manually")
        return
    pending = entry.data.get("notification_setup_pending", created)
    if "notification_setup_pending" in entry.data:
        # Before entry update listeners are registered, so this cannot reload it.
        data = dict(entry.data)
        data.pop("notification_setup_pending")
        hass.config_entries.async_update_entry(entry, data=data)
    if not pending:
        return
    eu = str(getattr(hass.config, "language", "es")).startswith("eu")
    if eu:
        title = "Eguraldi · Jakinarazpenak konfiguratu"
        message = (
            "**Abisu ofizialak**, **Laburpen programatua** eta **Arropa esekia** "
            "blueprintak prest "
            "dituzu [Planoak](/config/blueprint/dashboard) atalean. "
            "Ireki nahi duzuna eta sortu automatizazioa. Aukeratu Eguraldiren "
            "herria, hizkuntza eta kanalak (Telegram, mugikorra...). "
            "Hautatu hartzailea; Telegramen formatua automatikoa da.\n\n"
            "Bidalketa desaktibatuta dago. Aktibatu nahi baduzu, gaitu "
            "automatizazioko **Bidalketa aktibatu** aukera eta gorde. "
            "Abisu ofizialetarako, gaitu ondoren gertaerak "
            "[Eguraldi → Konfiguratu → Jakinarazpenak]"
            "(/config/integrations/integration/euskalmet_local) atalean. "
            "Laburpenak ez du etengailu hori behar."
        )
    else:
        title = "Eguraldi · Configurar notificaciones"
        message = (
            "Los blueprints **Avisos oficiales**, **Resumen programado** y "
            "**Ropa tendida** ya "
            "están disponibles en [Planos](/config/blueprint/dashboard). "
            "Abre el que quieras y crea una automatización. Elige localidad, "
            "idioma y canales (Telegram, móvil...). Selecciona el destinatario; "
            "Telegram prepara el formato automáticamente.\n\n"
            "Los envíos están desactivados. Para activarlos, marca **Activar "
            "envío** en la automatización y guarda. Para avisos oficiales, "
            "activa después los eventos en [Eguraldi → Configurar → "
            "Notificaciones](/config/integrations/integration/euskalmet_local). "
            "El resumen no necesita ese interruptor."
        )
    persistent_notification.async_create(
        hass,
        message,
        title=title,
        notification_id=f"{DOMAIN}_notification_setup_{entry.entry_id}",
    )
    return paths
