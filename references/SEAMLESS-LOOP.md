# Seamless Loop — cierre circular audiovisual

El objetivo es que la repetición del reproductor parezca una continuación del montaje. No modifica las reglas de las redes sociales ni fuerza la reproducción automática. No garantiza retención ni elimina pausas de buffering o transcodificación del canal.

## Dirección editorial

Para Reels, Shorts, TikTok y clips breves destinados a repetición, **planificar el loop por defecto cuando encaje con el guion**. Permitir desactivarlo por instrucción expresa o cuando un CTA final, crédito, advertencia, explicación o desenlace requiera un cierre autónomo. En formato horizontal aplicarlo cuando forme parte del mismo concepto; conservar guion y reloj compartidos.

- Hook inicial y remate final se escriben en pareja. El cierre puede dejar una frase abierta que se complete al reiniciarse («Todo comienza con…» / «Una idea»), siempre que el contenido siga siendo comprensible en una reproducción única. No repetir palabras innecesariamente ni cortar sílabas.
- Elegir un motivo propio de la producción (objeto, lugar, color, forma, encuadre o acción) para volver a él al final. Diseñar apertura teaser y cierre juntos: un acercamiento que desemboca en el primer plano inicial, y una apertura que continúa o invierte suavemente el movimiento. Igualar composición, posición, tamaño, iluminación, profundidad y dirección/velocidad de cámara en la unión.
- Mantener subtítulos y marca independientes; la última frase puede diferir de la primera. No congelar ni duplicar segundos del intro, insertar negro, cortar el CTA o retrasar la narración para fabricar el loop. Entregar portadas separadas si covers=true; si se desactivan, mantener gancho inicial visible.
- Diseñar la mezcla para la unión: comprobar el último y primer fragmento consecutivos, mantener nivel/ambiente musical compatibles, cerrar las palabras limpiamente. Un bed musical puede tener microfundido propio si se produce sin alterar el reloj; no cruzar ni duplicar voz automáticamente. No asumir que un fundido garantiza continuidad.

## Implementación local

En el manifiesto de composición de `motion_render.render`:
```json
{"loop": {"mode": "match-cut", "max_mad": 0.035}}
```

- `off` (predeterminado en el motor para compatibilidad): sin cambios.
- `match-cut` (preferido): el autor diseña los keyframes de apertura y retorno. La utilidad conserva cada fotograma y mide la diferencia media RGB normalizada entre primera y última base visual sin decorar. El umbral es configurable (0..1); si se excede, el render falla y elimina MP4/PNG parciales. Cero no significa continuidad perceptual perfecta.
- `return-blend`: recurso alternativo para fondos gráficos compatibles; `transition_frames` 2 a min(2 × FPS, mitad del clip), por defecto hasta 1 s. Usa smoothstep hacia el primer fotograma base dentro de la ventana final. No añade fotogramas ni audio. Puede generar imágenes fantasma: evitar en rostros, textos, CTA y cuando se requiere continuidad de cámara. Si no encaja, volver al match-cut diseñado.

El llamado a `decorate(im,t)` ocurre después del tratamiento de base: los subtítulos y overlays siguen el reloj real, no se clona el texto de apertura. No utilizar este módulo en un segmento interno salvo que su unión sea intencional; para producciones segmentadas diseñar el retorno global y medir la unión del MP4 final. La métrica no certifica semántica, velocidad, marca, sincronía ni audio. Analizar también los cambios de los fotogramas adyacentes; no interpretar la igualdad de dos frames como ausencia garantizada de tirón.

## QA del loop

1. Verificar el reloj exacto y que la primera/última base coincidan dentro del umbral; inspeccionar el reporte de pasos adyacentes.
2. Reproducir como mínimo tres ciclos consecutivos de la exportación final; revisar retorno visual, continuidad de cámara, texto, legibilidad, voces, ambiente y ausencia de negro, ghosting, clics o repetición de palabras.
3. Verificar cada formato y sus portadas, acuerdo con el manifiesto y marca. `tools/media_qa.py` inspecciona decodificación, formato, frames, duración, audio común por PCM SHA-256 y diferencia del primer/último fotograma codificado (incluye cualquier cambio deliberado de subtítulos). El salto de muestra de audio es solo diagnóstico; escuchar es obligatorio.
4. Registrar modo, motivo visual, frases inicial/final, clock, métricas, revisión audiovisual y resultado por formato. Si no pasa, corregir el montaje, no subir el umbral para ocultar una discontinuidad. Si el retorno no conviene editorialmente, documentar `off`.

La validación en plataforma real requiere una publicación de prueba autorizada; los archivos locales no certifican cómo un reproductor de terceros los repite.
