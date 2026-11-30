"""Conservative, destination-independent messages for official local warnings."""

import hashlib
import html
import json
import math
import re
from datetime import timedelta

from homeassistant.util import dt as dt_util

from .forecast_quality import alerts_are_fresh, forecast_is_fresh, recent
from .formatting import spanish_weather_condition
from .weather import WEATHER_MAP

RANK = {"yellow": 1, "orange": 2, "red": 3}
CAUSES = {
    "PERSISTENT_PRECIPITATIONS": ("lluvia persistente", "euri iraunkorra"),
    "HEAVY_PRECIPITATIONS": ("lluvia intensa", "euri handia"),
    "WIND_ON_EXPOSED_ZONES": ("viento en zonas expuestas", "haizea haizeguneetan"),
    "WIND_ON_NOT_EXPOSED_ZONES": ("viento", "haizea"),
    "HIGH_TEMPERATURES": ("temperaturas altas", "tenperatura altuak"),
    "LOW_TEMPERATURES": ("temperaturas bajas", "tenperatura baxuak"),
    "SNOW": ("nieve", "elurra"),
    "FROST": ("heladas", "izozteak"),
    "WAVES": ("oleaje", "olatuak"),
    "MARITIME_COASTAL_RISK": ("riesgo marítimo costero", "itsasertzeko arriskua"),
}


def plain(value):
    return re.sub(
        r"[\x00-\x08\x0b-\x1f]",
        "",
        html.unescape(re.sub(r"<[^>]*>", "", str(value or ""))),
    ).strip()[:2500]


def stamp(value):
    try:
        result = dt_util.parse_datetime(value) if isinstance(value, str) else value
        return result if result and result.tzinfo else None
    except (TypeError, ValueError, AttributeError):
        return None


def number(value):
    if isinstance(value, bool) or value is None:
        return None
    try:
        result = float(value)
        return result if math.isfinite(result) else None
    except (TypeError, ValueError):
        return None


def candidates(coordinator, zone, now):
    """Only explicit levels, local zone and verifiable non-expired periods."""
    if not alerts_are_fresh(coordinator, now):
        return []
    result = {}
    for item in coordinator.data.get("alerts", {}).get("alerts", []):
        if not isinstance(item, dict):
            continue
        start, end = stamp(item.get("starts_at")), stamp(item.get("ends_at"))
        # The explicit heading level describes this phenomenon; the document's
        # severity can be higher because it also contains other phenomena.
        level = item.get("level") or str(item.get("severity") or "").lower()
        if (
            level not in RANK
            or item.get("zone") != zone
            or not start
            or not end
            or end <= start
            or end <= now
            or start > now + timedelta(hours=48)
        ):
            continue
        cause = str(item.get("cause") or "UNKNOWN")
        identity = [
            zone,
            cause,
            dt_util.as_utc(start).isoformat(),
            dt_util.as_utc(end).isoformat(),
        ]
        key = hashlib.sha256(json.dumps(identity).encode()).hexdigest()
        descriptions = item.get("descriptions_by_language")
        if not isinstance(descriptions, dict):
            descriptions = {}
        record = {
            "key": key,
            "level": level,
            "cause": cause,
            "zone": zone,
            "starts_at": start.isoformat(),
            "ends_at": end.isoformat(),
            "phase": "active" if start <= now else "upcoming",
            "expires": end.timestamp(),
            "description": plain(item.get("description")),
            "descriptions_by_language": {
                lang: plain(descriptions.get(lang)) for lang in ("es", "eu")
            },
        }
        if key not in result or RANK[level] > RANK[result[key]["level"]]:
            result[key] = record
    return list(result.values())


def warning_message(item, locality, language="es"):
    eu = language == "eu"
    level = (
        {"yellow": "horia", "orange": "laranja", "red": "gorria"}
        if eu
        else {"yellow": "amarillo", "orange": "naranja", "red": "rojo"}
    )[item["level"]]
    cause = CAUSES.get(
        item["cause"], ("fenómeno meteorológico", "fenomeno meteorologikoa")
    )[eu]
    start, end = stamp(item["starts_at"]), stamp(item["ends_at"])
    begin = dt_util.as_local(start).strftime("%d/%m %H:%M %Z")
    finish = dt_util.as_local(end).strftime("%d/%m %H:%M %Z")
    title = f"Eguraldi · {plain(locality)}"
    if eu:
        message = (
            f"Abisu {level}: {cause}. {plain(locality)} udalerriari dagokion eremua."
        )
        period = f"Indarraldia: {begin} – {finish}."
    else:
        when = "en vigor" if item["phase"] == "active" else "previsto"
        message = f"Aviso {level} {when} por {cause} para la zona de {plain(locality)}."
        period = f"Vigencia: del {begin} al {finish}."
    detail = item["descriptions_by_language"].get(language) or item["description"]
    return {"title": title, "message": f"{message}\n{period}\n{detail}\nEuskalmet"}


def daily_message(coordinator, locality, sections, language, now, format="visual"):
    """Render the same verified data for text, visual and Telegram HTML delivery."""
    eu = language == "eu"
    visual = format != "plain"
    rich = format == "telegram_html"

    def text(value):
        return html.escape(str(value), quote=False) if rich else str(value)

    def bold(value):
        value = text(value)
        return f"<b>{value}</b>" if rich else value

    def icon(value):
        return value + " " if visual else ""

    def decimal(value, trim=False):
        result = f"{value:.1f}"
        if trim:
            result = result.removesuffix(".0")
        return result.replace(".", ",")

    data = coordinator.data or {}
    current, sky, limits_line, alerts = [], "", "", []
    if "current" in sections:
        for key, label, symbol, unit in [
            ("temperature", "Tenperatura" if eu else "Temperatura", "🌡", "°C"),
            ("humidity", "Hezetasuna" if eu else "Humedad", "💧", "%"),
            ("wind_speed", "Haizea" if eu else "Viento", "💨", "km/h"),
        ]:
            reading = (data.get("current") or {}).get(key) or {}
            value = number(reading.get("value"))
            if (
                value is None
                or (key != "temperature" and value < 0)
                or reading.get("stale") is True
                or not recent(
                    stamp(reading.get("observed_at")),
                    now,
                    timedelta(minutes=45),
                    timedelta(minutes=5),
                )
            ):
                continue
            shown = f"{decimal(value, key == 'humidity')} {unit}"
            current.append(
                icon(symbol)
                + text(label)
                + ": "
                + (bold(shown) if key == "temperature" else text(shown))
            )
    if "today" in sections and forecast_is_fresh(coordinator, "daily", now):
        today = dt_util.as_local(now).date().isoformat()
        for day in data.get("forecast_daily", []):
            if not isinstance(day, dict) or str(day.get("date", ""))[:10] != today:
                continue
            condition = WEATHER_MAP.get(str((day.get("weather") or {}).get("id", "")))
            labels = {
                "sunny": "oskarbi",
                "partlycloudy": "hodei tarteak",
                "cloudy": "hodeitsu",
                "fog": "lainoa",
                "rainy": "euria",
                "pouring": "euri handia",
                "snowy": "elurra",
                "snowy-rainy": "elur bustia",
                "lightning": "ekaitza",
                "lightning-rainy": "ekaitza eta euria",
                "hail": "kazkabarra",
            }
            symbols = {
                "sunny": "☀️",
                "partlycloudy": "🌤",
                "cloudy": "☁️",
                "fog": "🌫",
                "rainy": "🌧",
                "pouring": "🌧",
                "snowy": "🌨",
                "snowy-rainy": "🌨",
                "lightning": "⛈",
                "lightning-rainy": "⛈",
                "hail": "🌨",
            }
            if condition:
                label = (
                    labels.get(condition)
                    if eu
                    else spanish_weather_condition(condition)
                )
                if label:
                    sky = icon(symbols.get(condition, "🌦")) + text(
                        f"Gaur: {label}" if eu else f"Hoy: {label.lower()}"
                    )
            limits = day.get("temperatureRange") or {}
            low, high = number(limits.get("min")), number(limits.get("max"))
            if low is not None and high is not None and low <= high:
                maximum, minimum = (
                    ("Maximoa", "Minimoa") if eu else ("Máxima", "Mínima")
                )
                limits_line = (
                    icon("🔺")
                    + text(maximum)
                    + ": "
                    + bold(f"{decimal(high)} °C")
                    + " · "
                    + icon("🔻")
                    + text(minimum)
                    + ": "
                    + bold(f"{decimal(low)} °C")
                )
            break
    if "alerts" in sections:
        if not alerts_are_fresh(coordinator, now):
            alerts.append(
                icon("⚠️")
                + text(
                    "Ezin dira abisuak egiaztatu orain."
                    if eu
                    else "No se pueden comprobar los avisos ahora."
                )
            )
        else:
            warnings = candidates(coordinator, coordinator.api.alert_zone, now)
            if warnings:
                for item in warnings:
                    symbol = {"yellow": "🟡", "orange": "🟠", "red": "🔴"}[
                        item["level"]
                    ]
                    message = warning_message(item, locality, language)[
                        "message"
                    ].splitlines()
                    alerts.append(icon(symbol) + text("\n".join(message[:2])))
            elif not data.get("alerts", {}).get("alerts"):
                alerts.append(
                    icon("✅")
                    + text(
                        "Ez dago abisu meteorologikorik argitaratuta."
                        if eu
                        else "Sin avisos meteorológicos publicados."
                    )
                )
            else:
                alerts.append(
                    icon("⚠️")
                    + text(
                        "Kontsultatu Euskalmeten abisuen xehetasunak."
                        if eu
                        else "Consulta el detalle de los avisos de Euskalmet."
                    )
                )
    # Names are translated explicitly, independent of the host OS locale.
    local = dt_util.as_local(now)
    if eu:
        weekdays = [
            "Astelehena",
            "Asteartea",
            "Asteazkena",
            "Osteguna",
            "Ostirala",
            "Larunbata",
            "Igandea",
        ]
        months = [
            "urtarrila",
            "otsaila",
            "martxoa",
            "apirila",
            "maiatza",
            "ekaina",
            "uztaila",
            "abuztua",
            "iraila",
            "urria",
            "azaroa",
            "abendua",
        ]
        date = (
            f"{weekdays[local.weekday()]} · {months[local.month - 1]} "
            f"{local.day} · {local:%H:%M}"
        )
        title = f"Eguraldia · {plain(locality)}"
    else:
        weekdays = [
            "Lunes",
            "Martes",
            "Miércoles",
            "Jueves",
            "Viernes",
            "Sábado",
            "Domingo",
        ]
        months = [
            "enero",
            "febrero",
            "marzo",
            "abril",
            "mayo",
            "junio",
            "julio",
            "agosto",
            "septiembre",
            "octubre",
            "noviembre",
            "diciembre",
        ]
        date = (
            f"{weekdays[local.weekday()]} {local.day} de "
            f"{months[local.month - 1]} · {local:%H:%M}"
        )
        title = f"El tiempo en {plain(locality)}"
    body = [line for line in [sky, "\n".join(current), limits_line, *alerts] if line]
    message = icon("🌦") + bold(title) + "\n" + text(date)
    for block in body:
        if len(message) + len(block) + 2 > 3350:
            message += "\n\n" + text(
                "Laburpena moztuta. Kontsultatu abisu guztiak Euskalmeten."
                if eu
                else "Resumen recortado. Consulta todos los avisos en Euskalmet."
            )
            break
        message += "\n\n" + block
    return {
        "title": f"Eguraldi · {plain(locality)}",
        "available": bool(body),
        "message": message if body else "",
    }
