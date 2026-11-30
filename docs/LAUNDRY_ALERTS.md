# Avisos de ropa tendida

Disponibles desde Eguraldi 0.5.0. **Desactivados por defecto**, independientes para cada localidad. Funcionan dentro de Home Assistant aunque la tarjeta no esté abierta; no necesitan Microclima, humedad de otro proveedor ni un sensor propio.

## Configurar desde Home Assistant

1. Pulsa **Configurar avisos** en la tarjeta **¿Puedo tender fuera?** para abrir el formulario de esa localidad sin salir del panel. También puedes abrir **Ajustes → Dispositivos y servicios → Eguraldi → Configurar → Notificaciones → Ropa tendida · lluvia y viento**.
2. Elige un destino: una entidad de notificaciones, un servicio específico como el de tu móvil, o las notificaciones internas de Home Assistant. Debe estar configurado previamente en HA. No se selecciona ningún móvil automáticamente ni se utiliza el envío genérico `notify.notify`.
3. Configura lluvia o tormenta y/o viento fuerte. El umbral de viento es ajustable entre 10 y 100 km/h; por defecto, 30 km/h.
4. Elige antelación de 15, 30 o 60 minutos, horario permitido e intervalo mínimo de 30, 60, 120 o 240 minutos. Por defecto: 30 minutos, 08:00–22:00 y 120 minutos. Se usa la zona horaria de HA. Un horario puede cruzar medianoche; inicio y fin iguales permiten todo el día.
5. Activa los avisos y guarda. Esto **no inicia el seguimiento**.
6. Cuando tiendas, pulsa **Tengo ropa tendida** en la tarjeta **¿Puedo tender fuera?**. Al recogerla, pulsa **Ya he recogido la ropa**. También puedes usar la entidad interruptor del mismo nombre desde HA o en tus automatizaciones.

La sesión caduca a las 24 horas. Desactivar los avisos, cambiar de localidad, coordenadas, estación o destino cancela la sesión; hay que marcar de nuevo que tienes ropa fuera. Cambiar otras preferencias mantiene la sesión. Un reinicio conserva una sesión válida, los riesgos ya avisados y el intervalo mínimo. Los destinos no se exponen en las tarjetas ni en sus atributos.

## Blueprint y destinos configurables desde Notificaciones

Desde 0.15.0, **Ropa tendida** comparte el apartado **Notificaciones** con los avisos oficiales y el resumen diario. Su blueprint se añade automáticamente a **Planos**. No se activa ningún envío al actualizar, ni se cambia un destino directo que ya estuviera configurado.

Para elegir acciones de Telegram, móvil, voz o varios destinos:

1. En **Planos**, abre **Eguraldi · Ropa tendida / Arropa esekia** y crea una automatización. Elige localidad e idioma, activa tus canales y selecciona sus destinatarios. Desde 0.16.0 Telegram tiene selectores de bot/chat y tema opcional: el mensaje se prepara automáticamente. HA, móvil, Alexa y otros canales están en secciones desplegables. Las acciones manuales anteriores se conservan en Opciones avanzadas; elimínalas si activas un canal directo al mismo destino para evitar duplicados.
2. Activa **Activar envío**, guarda y habilita la automatización.
3. En **Eguraldi → Configurar → Notificaciones → Ropa tendida**, selecciona **Blueprint · elegir acciones de envío** como destino. Ajusta lluvia, viento, antelación, horario e intervalo mínimo; activa los avisos y guarda.
4. Al tender, marca **Tengo ropa tendida**. Al recoger, marca **Ya he recogido la ropa**. Los umbrales y el seguimiento se gestionan en Eguraldi; las acciones de entrega, en la automatización.

En este modo la tarjeta muestra **Aviso entregado a la automatización; revisa sus trazas**. No significa que Telegram o el teléfono hayan confirmado recepción. El evento se registra antes de emitirse y no se reproduce si la automatización estaba desactivada o falló el destino. Por eso debes configurar la automatización antes de iniciar el seguimiento. Se descartan eventos con más de cinco minutos, si ya no hay ropa fuera o si ha comenzado otra sesión. Ejecutar el blueprint manualmente sin un evento válido no envía una alerta simulada.

Los destinos directos anteriores siguen funcionando: elige **Home Assistant**, una entidad o un servicio de notificación si prefieres no utilizar el blueprint. Cada localidad usa un único modo de entrega; no se envía simultáneamente por el destino directo y por eventos del blueprint.

## Qué detecta y qué límites tiene

Se revisa cada minuto la previsión horaria que Eguraldi ya descarga: precipitación superior a cero o símbolos de lluvia/tormenta, y viento medio previsto por encima del umbral (incluida la igualdad). La API expresa el viento en m/s y Eguraldi lo convierte a km/h. No se inventan probabilidades, rachas ni una predicción de resolución inferior a una hora.

Se incluye el bloque horario en curso y el siguiente cuando entra en el margen elegido. El margen se calcula con **bloques de previsión**, no con un minuto exacto de llegada de la lluvia. El mensaje dice «próximamente» para que resulte natural al escucharlo. No sustituye la observación real ni garantiza que la ropa no se moje. Las previsiones no son específicas de un balcón.

Solo avisa si los avisos están activados, la ropa está marcada fuera, el horario permite avisos y el destino sigue disponible. Se pausa si la última descarga correcta supera dos horas o la emisión del documento supera doce horas. Fuera de horario no se encolan avisos antiguos: se reevalúa la previsión al volver al horario permitido.

Cada riesgo —lluvia y viento— avisa una sola vez por sesión. Si coinciden en el mismo bloque, se agrupan. El intervalo mínimo también impide avisos seguidos al iniciar otra sesión. No se generan notificaciones de prueba al configurar.

Para evitar duplicados tras un reinicio o una respuesta de entrega incierta, el intento se guarda **antes** de enviarlo. Si falla, la tarjeta muestra «No se ha podido confirmar la entrega del aviso» y ese riesgo no se reenvía automáticamente durante la sesión. Revisa el destino antes de iniciar una nueva sesión. «Aviso enviado» significa que HA aceptó la acción; no confirma que el teléfono lo haya mostrado.

Home Assistant permite [notificaciones mediante entidades](https://www.home-assistant.io/actions/notify.send_message/) y [servicios de notificación de sus integraciones](https://www.home-assistant.io/integrations/notify/).

## Capturas

Las capturas del README usan datos simulados y muestran la función desactivada. Para ver los controles activos en la demostración local se puede abrir `preview.html?view=drying&alerts=enabled`; esta demostración no envía mensajes.

## Mensajes de los avisos

Desde 0.5.2 los mensajes usan un lenguaje más natural, tanto en altavoces como en el resto de destinos. La localidad se sustituye por la de cada entrada.

- Lluvia: «Se espera lluvia próximamente en Ortuella. Si tienes ropa tendida, conviene recogerla».
- Viento: «Se espera viento fuerte próximamente en Ortuella. Si tienes ropa tendida, conviene recogerla».
- Ambos: «Se esperan lluvia y viento fuerte próximamente en Ortuella. Si tienes ropa tendida, conviene recogerla».

En euskera: «Laster euria espero da Ortuella inguruan. Arropa kanpoan baduzu, jasotzea komeni da», adaptando también el riesgo a viento o a ambos. La resolución horaria y los límites de la previsión se explican en la configuración y esta guía.
