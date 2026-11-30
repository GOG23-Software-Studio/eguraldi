![Eguraldi · GOG23 Software Studio](docs/studio-banner.svg)

# <img src="custom_components/euskalmet_local/brand/icon@2x.png" width="48" height="48" align="middle" alt=""> Eguraldi

**Castellano** · [Euskaraz irakurri](README.eu.md)

Un proyecto de [GOG23 Software Studio](https://github.com/GOG23-Software-Studio) · Mantenido por [@oyogor1985](https://github.com/oyogor1985)

El tiempo de Euskalmet y la planificación del día en Home Assistant: Microclima con validación local, recomendaciones para salir, tender y lavar el vehículo, avisos de ropa tendida y tarjetas incluidas.

[![Comprobaciones](https://github.com/GOG23-Software-Studio/eguraldi/actions/workflows/ci.yml/badge.svg)](https://github.com/GOG23-Software-Studio/eguraldi/actions/workflows/ci.yml)

[![Versión](https://img.shields.io/github/v/release/GOG23-Software-Studio/eguraldi)](https://github.com/GOG23-Software-Studio/eguraldi/releases)

Proyecto comunitario independiente, sin afiliación con Euskalmet ni con el Gobierno Vasco.

**Disponible en el catálogo general de HACS.** [Aprobada el 27 de noviembre de 2026](https://github.com/hacs/default/pull/14962). Busca **Eguraldi** en HACS / Marketplace; no necesitas añadir un repositorio personalizado.

![Página del tiempo de Eguraldi en escritorio, con datos simulados](docs/preview.jpg)

Una propuesta de panel con boletín, tiempo actual, previsión, radar y recomendaciones. La comparación, Microclima y el histórico se consultan en un modal, sin crear otra pestaña. La distribución es editable; el modal de este ejemplo utiliza **Browser Mod**, opcional y ajeno a Eguraldi. [Montar esta distribución](docs/DASHBOARD_LAYOUT.md).

![Modal de comparación, Microclima e histórico, con datos simulados](docs/detail-modal.jpg)

<details>

<summary>Ver la página y el modal en móvil, y el editor visual</summary>

![Eguraldi en móvil, con datos simulados](docs/preview-mobile.jpg)

![Modal de detalle en móvil, con datos simulados](docs/detail-modal-mobile.jpg)

![Editor visual de Eguraldi, con datos simulados](docs/preview-editor.jpg)

</details>

## Qué aporta Eguraldi

Eguraldi deriva de [Home Assistant Euskalmet, de Mitxol](https://github.com/mitxol/home-assistant-euskalmet), bajo licencia MIT. Conserva código de su base meteorológica y sus atribuciones. Comparte la API y las credenciales de Euskalmet; observaciones, previsiones, radar, históricos, mar y polen no se presentan como funciones exclusivas.

Su desarrollo propio se centra en conectar esa información con cada hogar:

- **Microclima:** compara la estación con un sensor exterior propio, aprende diferencias locales y reserva días separados para comprobar la mejora. Solo publica una estimación si supera los criterios; puede concluir «Sin mejora demostrada».
- **Planificación cotidiana:** franjas para salir y tender, y comparación de los próximos siete días para lavar el vehículo. Son orientaciones con límites visibles, no garantías meteorológicas.
- **Ropa tendida:** seguimiento y avisos dentro de HA, por localidad, con destino y umbrales configurables. Desactivados por defecto; requieren iniciar una sesión de ropa fuera.
- **Localidad y panel:** ubicación de HA u otros municipios, estación cercana modificable, tarjetas propias y editores visuales. Incluye cuatro presentaciones de avisos y una vista que reúne las recomendaciones.

[Comparación documentada con la original](docs/DIFFERENCES.md) · [Inclusión y validación en HACS](docs/HACS_READINESS.md)

## Notificaciones sin abrir el panel

Tres blueprints opcionales: **ropa tendida** con lluvia y viento, **avisos oficiales por zona**, filtrados por nivel y fenómeno, y **resumen programado** con hora, días y contenido configurables. Desde **0.16.0**, elige directamente los canales y destinatarios: Telegram (bot, chat y tema opcional), aplicación móvil, notificación de HA, Alexa u otras entidades de notificación. Telegram prepara el formato automáticamente; las acciones manuales quedan en opciones avanzadas. Mensajes en castellano o euskera, con envío **desactivado por defecto**. Accede desde **Configurar → Notificaciones** en la integración. [Configuración y límites](docs/NOTIFICATIONS.md).

**Desde Eguraldi 0.14.0, los blueprints se añaden automáticamente a HA al configurar la integración**, también al actualizar una instalación anterior. El de ropa tendida se añade desde 0.15.0. Están incluidos en el paquete: no necesitas importarlos desde GitHub. Si ya los habías importado, se reutilizan esas copias sin sobrescribirlas. Todavía debes crear y activar una automatización para cada envío; instalar Eguraldi no envía mensajes.

1. Configura primero el destino en HA: Telegram, la aplicación móvil u otro servicio de notificaciones.
2. Al finalizar la configuración de Eguraldi, puedes elegir **Mostrar la guía para configurar notificaciones al finalizar**. Aparecerá una notificación dentro de HA con los siguientes pasos. También puedes volver a **Eguraldi → Configurar → Notificaciones → Avisos oficiales y resumen diario → Abrir Planos** en cualquier momento.
3. En **Ajustes → Automatizaciones y escenas → Planos**, abre **Eguraldi · Avisos oficiales**, **Eguraldi · Resumen programado** o **Eguraldi · Ropa tendida** y crea una automatización. Elige localidad, idioma y sus opciones.
4. En **Acciones de envío**, añade tu servicio y destinatario. Para Telegram, selecciona el chat o su entidad de notificación y, si usas un grupo con temas, el **ID del hilo del mensaje**. Usa `{{ eguraldi_message }}` como mensaje y, si se admite, `{{ eguraldi_title }}` como título.
5. Activa **Activar envío**, guarda y comprueba que la automatización esté habilitada. **Solo para avisos oficiales**, activa después **Activar eventos de avisos oficiales** en la configuración de Eguraldi.

| Blueprint | Qué debes elegir |
| --- | --- |
| [Importar Avisos oficiales](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FGOG23-Software-Studio%2Feguraldi%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Feguraldi%2Fofficial_alerts.yaml) | Nivel mínimo, fenómenos y si avisar al publicarse o entrar en vigor. Sin seleccionar fenómenos se admiten todos. |
| [Importar Resumen programado](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FGOG23-Software-Studio%2Feguraldi%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Feguraldi%2Fdaily_summary.yaml) | Hora (inicialmente 09:15), días, contenido y formato. No necesita activar los eventos de avisos oficiales. |

Para **Ropa tendida**, configura primero su automatización en Planos. En **Notificaciones → Ropa tendida**, elige **Blueprint · elegir acciones de envío**, ajusta los umbrales y activa los avisos. Cuando tiendas, marca **Tengo ropa tendida**; al recoger, **Ya he recogido la ropa**. Los destinos directos anteriores se conservan. [Guía de ropa tendida](docs/LAUNDRY_ALERTS.md).

En el resumen, **Telegram HTML con negritas** requiere seleccionar también **HTML** en el modo de análisis de la acción de Telegram. Para **Visual con iconos** o los avisos oficiales usa **Texto sin formato**; para voz elige **Texto sencillo sin iconos** en el resumen. Las credenciales de Telegram se configuran en su propia integración de HA, no en Eguraldi.

Los enlaces de importación de la tabla son una alternativa si falta algún blueprint o utilizas una versión anterior. Las actualizaciones de HACS **no sobrescriben los blueprints existentes**. Cuando se anuncie un cambio del blueprint, usa su menú en **Planos → Volver a importar el plano** y revisa las opciones de tus automatizaciones. [Guía completa, comprobación y límites](docs/NOTIFICATIONS.md).

## Titulares de Eguraldi

Un carrusel de una línea con tiempo actual, lluvia y viento previstos, mínimas/máximas, planes, Microclima y actualizaciones, además de los avisos oficiales. Activa los temas, cambia su orden, velocidad y longitud desde el editor. Las probabilidades aparecen solo si la fuente las publica; los datos caducados se omiten. [Configurar titulares](docs/HEADLINES.md).

![Boletín Eguraldi en Home Assistant, con datos simulados](docs/news-headlines.jpg)

[Vista móvil](docs/news-headlines-mobile.jpg).

## Un mismo estilo en todas las tarjetas

Cabeceras con localidad, tipografía, espaciados y colores coherentes; mínimas en azul y máximas en naranja. [Ver conjunto actualizado](docs/visual-consistency.jpg) · [Criterios de estilo](docs/VISUAL_STYLE.md).

## Cuatro diseños de avisos, a tu elección

Elige por tarjeta desde el editor visual: **Lista**, **Banda en movimiento**, **Línea temporal** o **Titulares en una línea**. La banda y los titulares tienen pausa, detalle al pulsar y velocidad ajustable; respetan la reducción de movimiento.

[Ver banda](docs/alerts-ticker.jpg) · [Ver línea temporal](docs/alerts-timeline.jpg) · [Ver titulares](docs/alerts-headlines.jpg) · [Titulares en móvil](docs/alerts-headlines-mobile.jpg) · [Configuración](docs/ALERTS.md).

## Avisos claros, por fenómeno y periodo

![Avisos por nivel y periodo, con datos simulados](docs/alerts.jpg)

Distingue **En vigor**, **Próximos** y **Finalizados**, con el color de cada fenómeno, fechas y horas locales. Agrupa periodos del mismo fenómeno y permite desplegar el comunicado oficial íntegro. Los datos sin horario verificable se muestran aparte. [Vista móvil](docs/alerts-mobile.jpg) · [Cómo se interpretan](docs/ALERTS.md).

## Tu día con Eguraldi

Un resumen práctico para tu localidad: mejor franja para salir, ventana para tender, día para lavar el vehículo y avisos oficiales. Cada bloque abre su detalle sin salir del panel. Distingue entre condiciones poco favorables, orientación parcial y datos no disponibles; los horarios siempre incluyen su fecha.

![Resumen práctico del día con datos simulados](docs/day-summary.jpg)

[Opciones del resumen](docs/day-summary-editor.jpg): bloques visibles, orden, actividad y duración de salida, y ventana para tender. Se guardan por tarjeta desde el editor visual.

[Vista móvil](docs/day-summary-mobile.jpg) · [Configuración y límites](docs/DAY_SUMMARY.md). Disponible en el editor como **Tu día con Eguraldi** (`mode: day_summary`) y en la pestaña **Tu día** del panel completo.

## ¿Cuándo lavar mi vehículo?

Compara los próximos siete días para lavar cualquier vehículo. Destaca el primer día de la secuencia más larga con previsión sin lluvia, con al menos dos días consecutivos. Puedes consultar cada día y ver dónde cambia la previsión o faltan datos.

No promete horas de tiempo seco ni cuánto durará limpio: Euskalmet no ofrece probabilidad de lluvia ni viento en la previsión diaria. Todos los vehículos usan el mismo criterio. [Método y configuración](docs/VEHICLE_WASH.md).

![Mejor día para lavar el vehículo, con datos simulados](docs/vehicle-wash.jpg)

[Vista móvil](docs/vehicle-wash-mobile.jpg). Disponible en el editor como **¿Cuándo lavar mi vehículo?** (`mode: vehicle_wash`) y en la pestaña **Lavar vehículo** del panel completo.

## La mejor hora para salir

Elige **Paseo**, **Deporte** o **Con niños**, y una duración de **30, 60 o 90 minutos**. La tarjeta busca una franja favorable en las próximas 24 horas, propone hasta dos alternativas, orienta sobre paraguas y chaqueta e indica el primer empeoramiento posterior de lluvia, temperatura o viento, dentro de las seis horas siguientes con datos.

Cada franja muestra también el viento máximo previsto debajo de la temperatura, con el mismo estilo que Tender fuera.

La previsión es horaria: las salidas a media hora reutilizan esos bloques, sin inventar una predicción de 30 minutos. Todas las horas atravesadas deben tener datos; las condiciones adversas y los huecos impiden recomendar una franja. No necesita Microclima ni otros proveedores. [Reglas y configuración](docs/OUTING.md).

![La mejor hora para salir, con datos simulados](docs/outing.jpg)

[Vista móvil](docs/outing-mobile.jpg). Disponible en el editor como **La mejor hora para salir** (`mode: outing`) y en la pestaña **Salir** del panel completo.

## ¿Puedo tender fuera?

La vista **Tender fuera** (`mode: drying`) busca la mejor ventana de 2, 3 o 4 horas completas de las próximas 24 horas y ofrece alternativas. Compara lluvia, temperatura, humedad y viento; la velocidad del viento se ve también debajo de cada hora. Toca una hora para ver sus datos y los motivos, incluida la ayuda de la brisa al secado. El editor permite añadir una previsión horaria de la misma localidad como **complemento de humedad**: solo se usa esa variable y se indica su origen.

La previsión que publica actualmente Eguraldi no incluye humedad horaria. Sin un complemento, la tarjeta ofrece una ventana orientativa y deja la humedad sin datos; no usa la humedad actual como si fuera una previsión. No necesita Microclima ni sensores propios. [Configuración y reglas](docs/DRYING.md).

![Tender fuera: mejores franjas y motivos, con datos simulados](docs/drying.jpg)

[Vista móvil](docs/drying-mobile.jpg). Las recomendaciones son orientativas; la duración elegida es la ventana que buscas, no una promesa de tiempo de secado.

## Avisos de ropa tendida

**Opcionales y desactivados por defecto para todos los usuarios.** Desde las opciones de cada localidad puedes elegir el destino, lluvia y/o viento fuerte, umbral de viento, antelación, horario e intervalo entre avisos. Después marca **Tengo ropa tendida** en la tarjeta y **Ya he recogido la ropa** al terminar. El seguimiento funciona con la tarjeta cerrada y caduca a las 24 h.

La previsión es horaria y la antelación orientativa. Un aviso por tipo de riesgo y sesión, con protección frente a duplicados tras reiniciar. No se envían avisos hasta configurar y activar la función e iniciar una sesión. [Configuración y límites](docs/LAUNDRY_ALERTS.md).

## Microclima de tu casa

Eguraldi añade aprendizaje local con un sensor exterior propio: diferencias por hora y día/noche, cobertura de datos y validación en días separados. La estimación se activa solo si demuestra una mejora respecto a la estación. **No es una corrección de la previsión oficial.**

Actívalo en **Ajustes → Dispositivos y servicios → Eguraldi → Configurar → Microclima de tu casa**. Elige un sensor exterior protegido del sol directo. Aparece en el bloque desplegable de tiempo actual y como vista **Microclima** en el editor de tarjetas.

El aprendizaje empieza al activarlo: necesita al menos cinco días con datos para aprender y otros dos días completos para comprobar el resultado. Cambiar de sensor, estación o localidad reinicia el periodo. Todo se procesa dentro de HA, sin nuevas consultas a Euskalmet. [Método, requisitos y límites](docs/MICROCLIMATE.md).

El gráfico compara tu sensor, la estación y el ajuste local en los dos días reservados para validación. Muestra el error antes y después, la mejora de cada día y las condiciones para activar la estimación. Las barras de progreso separan horas, días de aprendizaje y días de validación; los días con poca cobertura no cuentan.

![Microclima: gráfico de validación y progreso con datos simulados](docs/microclimate.jpg)

[Vista móvil](docs/microclimate-mobile.jpg) · [Estado de aprendizaje](docs/microclimate-learning.jpg). Capturas de demostración con datos simulados; el estado «Validado» ilustra el resultado tras superar los requisitos, no el estado inicial.

## Instalar

[**Abrir Eguraldi en HACS**](https://my.home-assistant.io/redirect/hacs_repository/?owner=GOG23-Software-Studio&repository=eguraldi&category=integration)

1. Con HACS ya configurado, abre **HACS / Marketplace**, busca **Eguraldi** y abre el resultado de **GOG23-Software-Studio/eguraldi**. También puedes usar el enlace anterior.

2. Pulsa **Descargar**, instala la última versión estable y reinicia Home Assistant.

3. Ve a **Ajustes → Dispositivos y servicios → Añadir integración → Eguraldi**.

4. Introduce el correo de tu cuenta de [Open Data Euskadi](https://api.euskadi.eus/opendata-apikey/#/) y el contenido completo de `privatekey.pem`.

5. Deja seleccionada **Ubicación de Home Assistant**, o elige **Otra localidad**. Revisa el municipio y la estación antes de guardar.

6. Añade una tarjeta **Eguraldi** a tu panel. Elige la vista y la ubicación en el editor visual.
7. **Opcional: notificaciones y resumen diario.** Los blueprints ya aparecen en **Planos**. El asistente ofrece mostrar una guía al terminar; también puedes abrir **Eguraldi → Configurar → Notificaciones**. Crea y activa solo las automatizaciones que quieras. [Pasos de configuración](#notificaciones-sin-abrir-el-panel). Los envíos no se activan automáticamente.

Necesitas **Home Assistant 2026.8 o posterior**, Internet y una cuenta gratuita de Open Data Euskadi. Si no llega el correo de activación, revisa spam o prueba **Iniciar sesión con Google**. El asistente incluye el enlace para descargar tus claves.

La [inclusión en el catálogo general de HACS](https://github.com/hacs/default/pull/14962) está aprobada. La propagación inicial puede tardar hasta **8 horas** desde la aprobación; si todavía no aparece en tu catálogo, vuelve a comprobarlo más tarde. Si ya utilizabas Eguraldi como repositorio personalizado, **conserva la instalación y actualiza normalmente desde HACS**: no necesitas desinstalarla ni volver a introducir tus credenciales.

[Guía de instalación, actualización y solución de problemas](docs/INSTALLATION.md)

## Qué incluye

- Tiempo actual y resúmenes meteorológicos diarios, mensuales y anuales.

- Próximas 24 horas en cuatro filas de seis, con iconos animados y sin desplazamiento horizontal.

- Previsión de siete días con iconos y barras de mínimas y máximas.

- Radar animado centrado en la ubicación, marcador, zoom cercano, **Mi ubicación** y **Ver cobertura**.

- Histórico mensual y comparación de temperaturas con un sensor de tu casa.

- Avisos, previsión marítima, mareas y polen.

- Tarjetas incluidas sin Mushroom, button-card ni otros complementos.

## Ubicación y estación

La opción predeterminada usa la ubicación de HA. El municipio se identifica localmente con cartografía incluida de geoEuskadi: **no se envían las coordenadas de casa a un geocodificador**. La estación automática es la compatible más cercana a ese punto. Si cambias la ubicación global de HA, la entrada vinculada se actualiza; las localidades manuales permanecen independientes.

Desde **Configurar** puedes cambiar de localidad o estación. Los títulos, distancias, resúmenes e histórico de las tarjetas abiertas se actualizan sin recargar. Los identificadores de entidades se conservan. Al guardar otra localidad se restablece la estación automática.

Para añadir otra localidad, pulsa **Añadir servicio** y reutiliza la cuenta guardada en HA, sin introducir de nuevo la clave. Añade sus tarjetas y selecciona esa ubicación en el editor visual.

## Idioma

La configuración y las tarjetas están disponibles en **castellano y euskera**. Las tarjetas siguen el idioma del perfil de Home Assistant y se actualizan al cambiarlo. Los nombres de localidades y estaciones se conservan; los textos oficiales del proveedor mantienen su idioma de origen.

## Tarjetas

En **Añadir tarjeta → Eguraldi**, el editor permite elegir vista y ubicación, ajustar el zoom del radar y seleccionar un sensor para comparar. No hace falta escribir identificadores.

También puedes usar YAML:

```yaml
type: custom:euskalmet-local-card
mode: dashboard

```
| Vista | `mode` |
| --- | --- |
| Panel completo | `dashboard` |
| Tu día con Eguraldi | `day_summary` |
| Tiempo actual | `overview` |
| Próximas 24 horas | `hourly` |
| Próximos días | `daily` |
| Gráfico de temperatura y lluvia · 24 h | `hourly_chart` |
| Semana visual con máximas y mínimas | `daily_tiles` |
| Planifica las próximas horas | `planning` |
| Resumen de hoy | `summaries` |
| Microclima | `microclimate` |
| Tender fuera | `drying` |
| La mejor hora para salir | `outing` |
| Lavar vehículo | `vehicle_wash` |
| Histórico mensual | `history` |
| Radar | `radar` |
| Avisos | `alerts` |
| Boletín del tiempo y avisos configurable | `headlines` |
| Comparación de temperatura | `comparison` |
| Costa y ambiente | `environment` |

Con una sola ubicación se detecta automáticamente. Con varias, guarda la ubicación desde el editor; en YAML se puede fijar con `entry_id`. Los recursos se registran automáticamente. La instalación no modifica ni crea paneles personales.

![Gráfico, semana visual y planificador](docs/forecast-cards.jpg)

El gráfico separa temperatura y lluvia horaria (mm). La semana visual muestra lluvia solo si el proveedor la publica. El planificador distingue la racha máxima del viento máximo previsto y ofrece un radar desplegable. El radar usa mapa satélite por defecto, sin título superior; puedes elegir otro mapa en el editor. Los avisos mantienen una sola cabecera.

![Comparación de temperaturas e histórico mensual](docs/history-comparison.jpg)

El histórico incluye menús propios de medida y mes/año, con contraste oscuro, navegación por teclado y fechas en castellano o euskera.

![Eguraldi · radar · demo](docs/radar.jpg)

![Eguraldi · resumen / laburpena · demo](docs/summary.jpg)

El radar comparte el fondo y los controles de las demás tarjetas. Las barras diarias representan la mínima y la máxima sobre una escala común de la semana. Las capturas usan datos de demostración y la ubicación pública de la localidad.

La comparación utiliza estadísticas de HA en intervalos completos de cinco minutos: mínimas, máximas y medias de cada serie, y diferencia media solo en intervalos coincidentes. Las dos series usan la misma unidad. El histórico mensual muestra resúmenes diarios oficiales, con huecos en los días sin datos y sin extender el gráfico a los días futuros del mes actual.

## Vigencia y recuperación de datos

Las previsiones horarias y diarias tienen una vigencia independiente de las observaciones. Si caducan, se pausan las recomendaciones y las previsiones estándar de HA dejan de devolver esos datos antiguos. Las tarjetas reintentan las suscripciones fallidas automáticamente. [Comportamiento, diagnósticos y límites de la revisión](docs/RELIABILITY.md).

## Qué representan los datos

La estación mide en su propia ubicación y altitud. Se eligen estaciones meteorológicas activas con temperatura disponible y a menos de 120 km; otras magnitudes pueden faltar. La cercanía no garantiza condiciones idénticas a las de casa.

La previsión y los avisos corresponden a la localidad, aunque cambies de estación. El radar es regional; mar y mareas usan sus referencias del Cantábrico y Pasaia. El polen corresponde a una captadora de referencia y su muestra publicada.

La tarjeta muestra la humedad original de Euskalmet, incluso por encima del 100 %. Los atributos `raw_value` y `quality` conservan lectura y calidad. Las lecturas registradas en HA se mantienen al cambiar de estación; el histórico mensual consulta la estación seleccionada.

La detección local de municipios cubre los polígonos de Euskadi incluidos. Fuera de cobertura, en límites ambiguos o sin previsión inequívoca, se ofrece la elección manual.

## Privacidad y ayuda

El correo y la clave permanecen en HA; el acceso a Euskalmet se firma allí. Las tarjetas y el editor no reciben la clave. La búsqueda manual envía solo el nombre del municipio a Open-Meteo / GeoNames. El mapa obtiene teselas de Esri en el estilo oscuro predeterminado, u OpenStreetMap en sus estilos correspondientes. No hay telemetría del proyecto.

[Abre una incidencia](https://github.com/GOG23-Software-Studio/eguraldi/issues/new/choose) indicando versiones y pasos. No publiques claves, correo ni coordenadas. Consulta [VALIDATION.md](VALIDATION.md) para conocer las pruebas y sus límites.

El dominio `euskalmet_local` se mantiene por compatibilidad con las betas. Puede coexistir con otras integraciones y no las desinstala automáticamente.

## Créditos y licencia

MIT. La conexión a Euskalmet y las plataformas parten de [mitxol/home-assistant-euskalmet v2.12.9](https://github.com/mitxol/home-assistant-euskalmet/tree/v2.12.9), Copyright 2026 Mitxol. El asistente por localidad, selección y tarjetas integradas son trabajo de GOG23 Software Studio.

Datos: Euskalmet / Open Data Euskadi. Geocodificación: Open-Meteo / GeoNames. Iconos: Meteocons, Bas Milius. Mapas: Esri / OpenStreetMap; Leaflet incluido. Límites municipales: **Eusko Jaurlaritza / Gobierno Vasco. geoEuskadi.** [Fuente](https://www.geo.euskadi.eus/limites-administrativos-del-pais-vasco/webgeo00-dataset/es/).

[Licencia](LICENSE) · [Avisos de terceros](THIRD_PARTY_NOTICES.md) · [Contribuir](CONTRIBUTING.md)

## Apoyar el proyecto

Eguraldi es gratuito y de código abierto. Si te resulta útil y quieres apoyar el tiempo que dedico a desarrollarlo, puedes [invitarme a un café](https://www.buymeacoffee.com/oyogor). El apoyo es opcional y no desbloquea funciones.

<a href="https://www.buymeacoffee.com/oyogor" target="_blank" rel="noopener noreferrer"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me a Coffee" height="60" width="217"></a>
