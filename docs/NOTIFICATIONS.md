# Avisos y resumen programado

Desde Eguraldi 0.13.0 puedes recibir información aunque el panel de HA no esté abierto. Home Assistant debe seguir encendido y conectado. Desde 0.15.0 hay tres blueprints independientes: **Avisos oficiales**, **Resumen programado** y **Ropa tendida**, desactivados por defecto y sin destinatarios preseleccionados.

**Desde 0.14.0, los blueprints se añaden automáticamente cuando HA configura Eguraldi**, también tras actualizar una instalación anterior; el de ropa tendida se incorpora en 0.15.0. Se incluyen dentro de la integración, sin descargar archivos de GitHub durante ese proceso. Una plantilla en **Planos** no es todavía una automatización activa: debes crearla y habilitarla con su localidad, opciones y acciones de envío. Puedes usar solo los que quieras.

Si ya existe una copia importada con la misma URL de origen, se conserva y reutiliza, aunque hayas cambiado su nombre o contenido. No se sobrescriben archivos existentes ni automatizaciones. Una ruta ocupada por otro archivo se conserva y se usa un nombre alternativo. No se borran los blueprints al eliminar la integración, ya que pueden estar referenciados por tus automatizaciones.

## Configuración desde Home Assistant

1. Al finalizar la configuración inicial, Eguraldi ofrece **Mostrar la guía para configurar notificaciones al finalizar**. La guía aparece como notificación dentro de HA, sin envíos externos. Si se añaden los blueprints al actualizar una instalación anterior, también se ofrece la guía una vez. Puedes descartarla.
2. Abre **Ajustes → Dispositivos y servicios → Eguraldi → Configurar → Notificaciones**. El menú reúne **Avisos oficiales y resumen diario** y **Ropa tendida · lluvia y viento**. Para los blueprints abre **Ajustes → Automatizaciones y escenas → Planos**, donde aparecen las tres plantillas.
3. Crea una automatización, selecciona tu localidad de Eguraldi, el idioma del mensaje (castellano o euskera) y las opciones.
4. Activa los canales que quieras: **Telegram**, **Notificaciones de Home Assistant**, **Móvil**, **Alexa** u **Otros canales**. Selecciona sus destinatarios en el propio formulario. Todos empiezan desactivados.
5. En Telegram basta con seleccionar **Bot y chat**. Si utilizas un tema de grupo, escribe su número en **Tema del grupo**; vacío envía al chat general. El formato y las negritas del resumen se preparan automáticamente, sin variables ni acciones manuales. Las integraciones de destino deben estar configuradas previamente en HA. Móvil utiliza entidades `notify` de la aplicación Companion y Alexa las de Alexa Devices; servicios antiguos y otros casos están disponibles en **Opciones avanzadas → Otras acciones**.
6. Activa **Activar envío** en el blueprint, guarda y habilita la automatización. **Para avisos oficiales, activa después el interruptor de eventos en Notificaciones → Avisos oficiales y resumen diario**. El resumen programado no necesita ese interruptor. Para ropa tendida, sigue los pasos específicos de abajo.

## Ropa tendida

En **Notificaciones → Ropa tendida**, elige **Blueprint · elegir acciones de envío** como destino y configura lluvia, viento, antelación, horario e intervalo. Crea y habilita primero la automatización del blueprint **Ropa tendida** con los canales y destinatarios que elijas; después activa el seguimiento cuando tiendas mediante **Tengo ropa tendida**. No necesita activar los eventos de avisos oficiales. [Guía completa y límites](LAUNDRY_ALERTS.md#blueprint-y-destinos-configurables-desde-notificaciones).

Los destinos directos de versiones anteriores se conservan y siguen disponibles. El modo blueprint emite un evento para una sesión válida; la tarjeta no confirma la entrega al destinatario. Consulta las trazas de la automatización. No hay envíos por configurar o instalar esta función.

Instalar o actualizar Eguraldi desde HACS no crea automatizaciones ni reemplaza las existentes. No se modifica ningún resumen diario que ya tengas. En versiones anteriores a 0.14.0, o si falla la instalación de los archivos, puedes importar [Avisos oficiales](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FGOG23-Software-Studio%2Feguraldi%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Feguraldi%2Fofficial_alerts.yaml) o [Resumen programado](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FGOG23-Software-Studio%2Feguraldi%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Feguraldi%2Fdaily_summary.yaml) manualmente. Esos enlaces sí requieren acceso a GitHub desde HA; también puedes pegar la URL del archivo en **Planos → Importar plano**.

## Avisos oficiales de tu zona

Puedes elegir nivel mínimo (amarillo, naranja o rojo), fenómenos y cuándo recibirlos: al publicarse para las próximas 48 horas o cuando entren en vigor. El nivel mínimo inicial es **naranja**. Sin seleccionar fenómenos se admiten todos.

El mensaje incluye localidad, nivel, fenómeno, periodo con fecha y hora local, texto oficial y fuente. Se refiere a la **zona de avisos de la localidad**, no a una predicción exacta para tu vivienda. Solo se envían periodos verificables, no finalizados y con datos completos actualizados en los últimos 45 minutos.

Eguraldi recuerda los avisos procesados entre reinicios. Una subida de nivel puede generar otro aviso. En el modo «al publicarse» no se repite simplemente por entrar en vigor; en el modo «en vigor» se espera al comienzo. Un cambio de localidad reinicia el ámbito; cambiar de estación no lo reinicia. No se notifican cancelaciones ni finales.

**Configura y habilita primero la automatización, y activa el monitor al final.** Los eventos procesados mientras una automatización estaba deshabilitada o filtraba ese aviso no se reproducen después. Al habilitar el monitor, los avisos vigentes no procesados pueden notificarse inmediatamente.

El registro local evita repeticiones; no es una confirmación de entrega. Si HA se interrumpe entre guardar el registro y ejecutar la automatización, o falla el destino, el mensaje puede no llegar y no se reintenta automáticamente. Consulta las trazas de la automatización y el estado de tu servicio de notificaciones. Estos mensajes complementan los canales oficiales.

## Resumen a la hora elegida

Elige hora, días y contenido. La hora inicial es **09:15**, pero el envío está desactivado hasta que lo actives expresamente.

- Temperatura, humedad y viento medidos en la estación, si cada medición tiene menos de 45 minutos. La etiqueta del mensaje es «Temperatura». La humedad conserva el valor publicado, sin limitarlo artificialmente al 100 %.
- Previsión de hoy: estado del cielo y mínima/máxima cuando la fuente los proporciona y la previsión está actualizada.
- Avisos oficiales publicados para tu zona. Si no se pueden comprobar, se indica; no se anuncia que no haya riesgos basándose en datos caducados.

No se inventan probabilidades de lluvia ni se usa la temperatura de la estación como si fuera una medición de tu casa. Las secciones sin datos se omiten, salvo la indicación de avisos no comprobables. Si no hay contenido, no se ejecuta el envío. Si HA estaba apagado a la hora programada, no se recupera ese envío.

La acción **Eguraldi: Generar resumen de notificación** (`euskalmet_local.notification_summary`) permite obtener el texto para otras automatizaciones. Devuelve `title`, `message`, `telegram_message` y `available`; por sí sola no envía nada.

Desde **0.16.0**, Telegram prepara automáticamente HTML con negritas; Alexa recibe texto sin iconos. El selector de formato se aplica al resto de canales y a las acciones avanzadas. Fechas en castellano o euskera y valores con coma decimal; temperaturas y viento con un decimal. La línea del cielo muestra directamente su descripción, por ejemplo «☀️ Soleado».

Para actualizar un blueprint ya importado, abre **Ajustes → Automatizaciones y escenas → Planos → menú del blueprint → Volver a importar el plano**. Se conservan horario, localidad y acciones anteriores. Los canales nuevos empiezan desactivados: al activar Telegram directo, **elimina la antigua acción de Telegram en Opciones avanzadas** si envía al mismo chat, para evitar dos mensajes. No se modifican automáticamente tus automatizaciones.

El resumen muestra nivel, fenómeno y periodo de cada aviso, sin repetir el comunicado completo. Se limita a 3500 caracteres para facilitar el envío; si hay demasiados avisos, indica que se ha recortado y remite a Euskalmet. Los avisos individuales sí incluyen el texto oficial, limitado a 2500 caracteres de detalle.

## Acciones avanzadas (opcional)

Para comprobar el formato dentro de HA, puedes elegir **Notificaciones persistentes: Crear** e introducir las dos variables de mensaje y título. Para Telegram o el móvil, selecciona la acción correspondiente de tu instalación y su destinatario. Eguraldi no solicita tokens de Telegram ni guarda credenciales de esos servicios.

Para el resumen con formato **Telegram HTML con negritas**, selecciona **HTML** en la acción de Telegram. Para los avisos oficiales y los formatos visual o sencillo, selecciona **Texto sin formato**: el comunicado puede contener caracteres especiales. Puedes comprobar el texto con la acción de resumen, que no envía mensajes.

## Comprobar y mantener las automatizaciones

En el **resumen programado**, el menú **Ejecutar acciones** envía una prueba real a los destinos configurados si **Activar envío** está activo y el día actual está seleccionado. Después abre **Trazas** para comprobar el resultado. Los **avisos oficiales** necesitan un evento meteorológico válido: ejecutarlos manualmente sin ese evento no simula una alerta.

Una actualización de Eguraldi desde HACS no reimporta los blueprints ni crea automatizaciones. Si las notas de una versión piden actualizar el blueprint, usa **Planos → menú del blueprint → Volver a importar el plano** y revisa las automatizaciones que lo utilizan. No es necesario reimportarlo para cada actualización de la integración.
