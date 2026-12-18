# QA — CODE ART Direct 0.1.0

- Se verificaron 393 archivos conservados del motor rc.25 mediante SHA-256 contra su ZIP original. No se modificaron. Se omitieron `output/`, `qa/` y cachés generadas para reducir peso.
- Se ejecutó la detección local de capacidades: Python 3.13.5, FFmpeg, FFprobe, Chromium, Node 22, Pillow, NumPy, SciPy y OpenCV presentes; Blender, Piper, Whisper y SCULTA/Forma no detectados. No se instaló software.
- El contrato del nuevo ejemplo CA-DIRECT-SMOKE pasó la validación. Render real: 72 fotogramas, 360×640, 24 FPS, 3.0 s, dos segmentos. Decodificación íntegra correcta. SHA-256 del MP4: 235041e6fb7f3086514a34e9262dafd15023ac15243a42dac118caf55e51355f. El ejemplo solo contiene un tono, no voz.
- El identificador del submódulo Studio permanece rc.3; el paquete del motor es rc.25 y la metodología Direct es 0.1.0.
- No se ejecutó la totalidad de la suite histórica, ni una producción comercial nueva, ni una prueba independiente de la metodología en otro chat. La activación de herramientas, permisos y proveedores depende del entorno anfitrión.
- No se publicaron cambios en GitHub ni se consumieron créditos de voz. El ZIP contiene recursos gráficos aprobados que deben tratarse como material privado.

## Direct 0.2.0 — doble formato
- Motor heredado intacto. Nuevos contratos, ejemplo con encuadres independientes y coordinador opcional.
- Siete pruebas de contrato satisfactorias (formato, reloj, escenas, audio, subtítulos, semilla y caso válido).
- Render real de revisión: 640×360 y 360×640, 72 fotogramas cada uno, 24 FPS, 3 s; H.264/AAC, decodificación íntegra. Audio PCM decodificado idéntico. El audio es un tono de control, no voz. Resultados en `examples/dual-format/render-qa.json`.
- No se ensayó Full HD ni la suite histórica completa en esta revisión; no se publicó código ni se consumieron créditos. La autonomía del flujo en un chat nuevo depende del entorno.

## Direct 0.3.0 — protocolo de transferencia de narración

- Protocolo predeterminado en SKILL, AGENTS, LEEME y version.json. Manifiesto portátil y validador local opcional. Sin nuevas dependencias de Python.
- 15/15 pruebas satisfactorias: ocho de transferencia (archivo válido, falta, entrega parcial, corrupción, duración, duplicados, rutas y enlaces simbólicos), siete de contrato dual heredado.
- Verificación de dos MP3 reales previamente adjuntados: Ale 12.08 s e Ingrid 12.64 s de audio decodificado, coincidentes con el manifiesto; SHA-256 calculados. El informe valida archivos, no identidad ni calidad auditiva. Los MP3 no se incluyen en el ZIP.
- Los 393 archivos del motor permanecen idénticos a 0.2.0 (SHA-256). No se generaron nuevos videos ni narraciones, ni se realizaron llamadas a ElevenLabs, ni se publicaron cambios. No se reejecutó la suite histórica del motor.
- Pendiente: validación de la interacción completa en otro chat y una nueva producción dual narrada en Full HD. La importación automática sigue sin verificarse.

## Direct 0.4.0 — Generative Cinema

- Inspección de dos MP4 de referencia: H.264/AAC, 1280×720 y 720×1280, 30 FPS, 380 fotogramas y 12.666667 s cada uno. Las muestras a 0.5, 4, 8 y 11.8 s muestran gráficos tipográficos e iconos sin el personaje ni locaciones ilustradas de referencia.
- GIF de Ahtziri: 328×587, 8 cuadros, 220 ms/cuadro. GIF educativo: 553×309, 9 cuadros, 700 ms/cuadro. Son referencias de dirección artística y pose, no másteres de video.
- Diez pruebas locales de visual_gate satisfactorias con imágenes sintéticas: contrato válido, aprobación pendiente, formato faltante, origen incorrecto, imagen no aprobada, hash incorrecto, aspecto incorrecto, recorrido de ruta, enlace simbólico y duración inválida.
- No se generaron nuevas imágenes ni audios, ni se ejecutó un render comercial de 0.4.0. La eficacia del flujo en un chat independiente requiere una prueba real. El validador verifica estructura, no origen neuronal ni calidad artística.
- El repositorio ligero sigue sin incluir la biblioteca y el motor completo rc.25. No se modificó la visibilidad ni se introdujeron automatizaciones GitHub Actions.

## Direct 0.5.0 — Editorial Cinema

- Inspección de tres muestras visuales por cada uno de seis videos externos (18 fotogramas), con duraciones aproximadas de 38, 80, 67, 73, 29 y 66 s. Se observaron escenas narrativas, objetos y escenarios estilizados, comparaciones, cortes explicativos y personajes de estilos variados. Se contrastó con las primeras imágenes de los GIF de memoria humana y Ahtziri. No se replican sus activos ni se infiere su tecnología interna.
- Auditoría del árbol activo de 0.4.0: 14 archivos de texto/código, sin imágenes, locaciones o mallas binarias. Se reemplazan las reglas artísticas activas, se añade una ficha facial textual y se conserva el historial sin reescribirlo. Los archivos antiguos fuera del repositorio no se incorporan.
- El validador visual y su suite se conservan sin modificación; el identificador técnico de manifiesto generative-cinema se mantiene por compatibilidad. Las pruebas históricas no constituyen una certificación del nuevo comportamiento generativo. No se generaron imágenes o videos nuevos en esta revisión, ni se consumieron créditos. Queda pendiente la prueba de producción completa en un chat independiente y la validación perceptual de identidad facial.

## Direct 0.5.1 — Presencia de personajes

- Contrato editorial: al menos un personaje visible en las imágenes de cada formato de toda producción promocional, informativa o educativa. Ahtziri requiere lectura de su ficha facial JSON antes de generar imágenes.
- Se conservan la salida dual, el protocolo de audio, la aprobación visual y la prohibición de rigs y activos históricos. El manifiesto de ejemplo documenta personajes visibles; su presencia debe comprobarse por inspección visual.
- Alcance documental y de configuración. No se modifican el validador estructural, su suite ni la ficha facial. No se ejecuta una nueva producción audiovisual ni se generan imágenes o narraciones en esta revisión.

## Direct 0.6.0 — Selección de reparto

- Actualización de facciones de Ahtziri y creación de Arturo mediante descripción textual de referencias visuales. No se distribuyen fotografías. Las descripciones son aproximadas; no constituyen una verificación biométrica.
- Reglas de reparto por identidad solicitada, personaje masculino/femenino y grupo diverso, con prioridades explícitas y excepción por incompatibilidad narrativa. Se conserva el mínimo de un personaje por formato y la aprobación visual.
- Verificación de consistencia de JSON, referencias de perfiles, prioridades, manifiesto de ejemplo y configuración de salida. No se modifica el validador estructural ni su suite. No se generan imágenes, audios ni videos en esta revisión; pendiente comprobar semejanza y selección de reparto en una producción nueva.

## Direct 0.7.0 — Estilo e identidad

- Inspección de seis fotogramas por cada uno de dos videos de revisión: 1920×1080 y 1080×1920, 30 FPS, 379 fotogramas, 12.633 s. Se observó dirección fotográfica y secuencias de presentación, acompañamiento y graduación.
- Comparación descriptiva de dos recortes de referencia facial con fotogramas de ambos formatos: se refuerzan mejillas, contorno ovalado, mentón redondeado y rasgos naturales; se reduce la tendencia a estilización facial y reflejos capilares excesivos. No es una identificación biométrica ni una medición de similitud.
- Verificación de consistencia de catálogo, alias, referencias, configuración, fichas y manifiesto de ejemplo. Se mantiene el validador estructural anterior; no evalúa estilo ni identidad. No se publican fotografías, videos o recortes comparativos. No se generan imágenes nuevas en esta revisión; pendiente validar semejanza y estilos con una producción real.

## Direct 0.7.1 — Audio inicial

- Se incorpora una excepción documentada de aprobación previa con narración inicial completa y verificada, manteniendo la revisión visual interna, las reglas de reparto y estilo, y el audio común.
- Se añaden ocho casos de prueba al validador para cubrir el modo directo y sus bloqueos. La verificación de declaraciones no certifica por sí sola el audio ni la revisión perceptual. No se realiza una nueva producción audiovisual.

- Ejecución local de `python -m unittest discover -s tests -v`: 18/18 pruebas satisfactorias, incluidas ocho nuevas. Los hashes Git de ambos archivos Python coinciden con los del árbol publicado. No equivale a una prueba de producción audiovisual completa.

## Direct 0.8.0 — Identidad visual y teaser

- Referencia rectora: compusers/ArturDevs-CHATGPT ad130151ec4add73a7d6f0ff8ec10ddd81941229; CODE ART base 601e9a4badbdf3de09ee20d43d75572df17b4398.
- Inspección local de los activos SVG/JSON oficiales: 19 figuras y 16 degradados coinciden en sus atributos y valores; SVG 750×750 con rasterización CairoSVG RGBA y fondo transparente; no se encontraron referencias externas de recursos. Se conservan los bytes originales mediante verificación de hashes Git.
- Política de marca habilitada por defecto y desactivación explícita, portadas independientes, apertura sin negro y reloj maestro conservado. Ejemplos de manifiesto con revisión pendiente. No se modifica el validador de escenas ni su suite. No se ha renderizado un videoclip nuevo ni probado el comportamiento de galerías; la aplicación de marca y teaser depende del compositor y debe verificarse en cada producción.

## Direct 0.9.0 — Motion Cinema

- Base: 3d202c85bb6b5165c8fc7890c8009cafbdd50985; referencia rectora ad130151ec4add73a7d6f0ff8ec10ddd81941229, consultada en el análisis anterior.
- Nueve pruebas locales de motion: movimiento, determinismo, interpolación, partículas, hash, ruta, orden de keyframes, valores no finitos, opacidad y límites de fotograma (9/9 casos). Python y Pillow 12.3.0; FFmpeg local.
- Dos renders sintéticos de cuatro segundos, 640×360 y 360×640, H.264, 30 FPS, 120 fotogramas cada uno según ffprobe; decodificación completa. Se utilizó el isotipo oficial rasterizado en una capa con posición independiente por formato; primer fotograma guardado como PNG. Los renders son silenciosos y gráficos programáticos de laboratorio, no arte neuronal ni producción final. No se valida todavía exportación Full HD narrada ni movimiento adaptativo automático de marca. El módulo no agrega audio, portada artística o marca automáticamente. La suite anterior y las fichas de identidad permanecen sin modificar.

## Direct 0.9.1
Cinco casos de prueba nuevos ejecutados satisfactoriamente en la suite local acumulada de Motion Cinema. Fuente y pruebas comparadas mediante hashes Git antes de publicar. No certifica producción narrada ni resultados artísticos.

## Direct 0.9.2
Cinco casos nuevos satisfactorios en la suite local acumulada de Motion Cinema; hashes de fuentes y pruebas verificados. No certifica producción narrada.

## Direct 0.9.3
Cinco casos nuevos satisfactorios en la suite local acumulada: profundidad relativa, capas en pantalla, identidad inicial y límites. Hashes de fuentes y pruebas verificados. Compatibilidad con los nueve tests de composición 0.9.0 en la ejecución acumulada.

## Direct 0.9.4
Suite local acumulada: 29/29 pruebas (9 de 0.9.0 y 20 nuevas). Se ejecutaron dos MP4 sintéticos de 4 s, 640×360 y 360×640, 120 fotogramas cada uno a 30 FPS, H.264 y decodificación completa, con isotipo rasterizado, subtítulos de tiempos sintéticos, cámara 2.5D, barra de progreso, flujo e interruptor. Se guardaron PNG iniciales decorados. Las pruebas de visual_gate históricas no se reejecutaron en esta sesión y su fuente no se modifica. No se utilizó narración, arte neuronal, servicios externos ni se certificó calidad comercial. Los hashes de fuentes y pruebas se contrastan antes de publicar.

## Direct 0.9.5 — Seamless Loop y QA de salida

- Base verificada: 71a07242817b1dd91345a2df3b7777431230e532; marco rector ad130151ec4add73a7d6f0ff8ec10ddd81941229. Los 35 blobs de base coinciden con los hashes Git de la revisión. Suite completa inicial 47/47; suite tras cambios 55/55, incluidas ejecución real de render, rechazo de unión inválida, conservación del texto en la apertura y rechazo de reloj/formato/audio incorrectos.
- Referencia privada analizada únicamente en el entorno local: 720×1280, 30 FPS, duración de video 79 s. Muestreo al comienzo, intermediarios y cierre: retorno al mismo encuadre mediante acercamiento al objeto, seguido por un alejamiento al reinicio; el texto final enlaza semánticamente al inicial. Diferencia RGB normalizada de primer/último fotograma (360×640) 0.02884, región superior 0.01948. No se distribuyen video ni fotogramas de referencia, ni se infiere su método de producción.
- Laboratorio sintético Full HD reproducible: `python examples/loop_lab.py --output /ruta/nueva --font /ruta/DejaVuSans.ttf`. FFmpeg/FFprobe, Pillow, Inkscape y fuente local; no se instalaron dependencias ni se usaron proveedores pagados. Dos MP4 1920×1080 y 1080×1920, 90 fotogramas cada uno, 30 FPS, 3 s, H.264/yuv420p y AAC 48 kHz mono con PCM SHA-256 idéntico. Decodificación completa y PTS uniformes verificados. Se reutilizó el logo oficial y se inspeccionaron muestras de inicio, intermedio y cierre; arte geométrico sintético, subtítulos de tiempos de prueba y tono de control sin voz.
- Comparación en base no codificada: sin retorno MAD 0.06442 horizontal y 0.06591 vertical; con match-cut diseñado 0.0 en ambos. La unión codificada con subtítulos intencionalmente distintos presenta MAD aproximada 0.00342 / 0.00349. No es puntuación perceptual ni garantía de retención. La mezcla común tiene un salto de muestra de frontera 0.000061 sobre escala normalizada.
- Evidencia reproducible: `tests/reports/0.9.5.json`; el control técnico no certifica sincronía semántica, calidad de personaje, arte original neuronal, voz ni reproducción de terceros. No se realizó una nueva producción comercial, ni una prueba independiente en otro chat. No promover estable hasta cumplir ROADMAP.md.

## Direct 1.0.0-rc.1 — Control de promoción

- Base 0.9.5 publicada y verificada: 53b5af2767f23a0fe5649e76046dc9667f1f89c3; los 44 blobs remotos coinciden con la revisión local.
- Suite acumulada: 60/60 pruebas satisfactorias, incluyendo cinco casos nuevos del gate (todos presentes, estado pendiente/fallido, criterio faltante, evidencia ausente y estado inválido).
- `python tools/release_gate.py` devuelve código 1 intencionalmente con cinco bloqueos: arte neuronal original, narración y sincronía, revisión perceptual de tres ciclos, activación y recuperación independiente, aceptación del mantenedor.
- La matriz mantiene el candidato sin aprobación estable. No se reinterpreta la prueba sintética como evidencia de producción narrada.

## Direct 1.0.0-rc.2 — Configuración adaptativa

- Base remota: 6b243b4ddc9e1d3695012f18a2f9cefd8847e062 (47/47 blobs locales coinciden); marco rector ad130151ec4add73a7d6f0ff8ec10ddd81941229.
- Suite acumulada: 121/121 casos, 61 adicionales. Resolución directa/incompleta, precedencia de configuración, preset, casting cero y perfiles registrados, hashes, revisión explícita, reanudación, repetición de menú/respuesta, reserva por toma y recuperación sin doble consumo, validación MP3/WAV y compatibilidad schema 1. Prueba de salida Full HD vertical silenciosa real: fixture de seis fotogramas, 30 FPS. No es producción artística.
- Ejecución real de script del menú generado mediante Node y DOM simulado: cambios de preset, controles condicionales, campos fijos, JSON de respuesta y copia; CLI de inicio, reanudación, respuesta y repetición idempotente. No es validación de UX en navegador. Chromium no pudo arrancar (binario inexistente), y no se instalaron dependencias. Validación visual responsive y modales reales del anfitrión pendientes.
- Producción promocional rc.1: 10 imágenes neuronales originales, ocho escenas y dos videos de 1342 fotogramas, 44.733 s, 30 FPS, con una voz Esteban de ElevenLabs descargada directamente, 93 palabras con tiempos del proveedor. Revisión y aceptación de ambas versiones por mantenedor, 2026-12-16. Se revalidaron bytes de voz (44.72163 s) y los MP4 reales con los nuevos validadores; Full HD dual, decodificación íntegra y mezcla PCM idéntica. Tres ciclos de cada formato decodificados sin errores y muestreo visual de empalmes previamente revisado; no se afirma escucha perceptual continua de los tres ciclos.
- Evidencia resumida sin medios privados: tests/reports/1.0.0-rc.2.json. Marco de aceptación actualizado para arte y narración reales; puerta estable aún bloqueada por revisión perceptual completa, activación/recuperación independiente y aceptación de publicación estable. No se realizaron nuevas generaciones pagadas en rc.2.

## Studio 0.5.0-alpha.1 — recuperación y karaoke

- Suite acumulada: `python -m unittest discover -s tests -v`.
- Interrupción real de proceso POSIX y reanudación: `PYTHONPATH=. python tests/studio_interrupt.py`.
- Menú: `node tests/studio_menu_smoke.mjs` (DOM simulado); `PYTHONPATH=. python tests/studio_menu_browser.py` (navegador real requerido).
- Fixtures sintéticos con audio común y video Full HD en ambas orientaciones, fotogramas de karaoke muestreados, área visible de marca, desactivación, corrupción y firma de cache.
- Alineación a letra con palabras temporizadas observadas: verificar repeticiones, acentos, ausencia de interpolación, huella de audio ajeno y puerta de revisión. El adaptador ASR opcional necesita instalación/pesos locales; su precisión cantada no está certificada.
- Informe: `tests/reports/studio-0.5.0-alpha.1.json`; la matriz `studio/acceptance.json` conserva bloqueos de estabilidad.

## Studio 0.6.0-beta.1

- Suite acumulada Python: 162/162 aprobadas (78.843 s) con Python 3.12.16 y FFmpeg 7.1.6. Direct preservado.
- Interrupción de proceso real y reanudación: 8 artefactos verificados reutilizados; ambos formatos decodificados. Tras eliminación de una carpeta de proyecto de laboratorio, restauración en directorio nuevo con 9 checkpoints reutilizados y MP4 parcial con hash idéntico.
- Cambio de audio con reloj idéntico: 5 dependencias visuales recuperadas, pista final distinta; reclock exacto al fotograma y bloqueo de revisión.
- Dos EDL reales de 32 cortes cada una: inventario, intervalos y reloj del maestro de reemplazo verificados; borradores portables reimportados. Respaldo privado guardado y recuperado byte por byte. No contiene render final real ni marcas de palabra verificadas. No incluir identificadores de clientes o medios privados en el repositorio.
- Validaciones DOM: Studio 13, Academy 11 y menú Direct. Navegador real bloqueado por ausencia del ejecutable Chromium (wrapper termina 127).
- ASR local sin dependencia/pesos en el entorno; no simular canto ni consumir proveedor. Gate estable continúa bloqueado por revisión audiovisual real, activación/reanudación en conversación independiente, navegador, piloto Academy y aceptación.
- Informe reproducible: `tests/reports/studio-0.6.0-beta.1.json`. Ejecutar `python -m studio doctor` y `python -m studio gate`; el segundo retorna 1 con bloqueos.


## Studio 0.6.1-beta.1 — alineación revisable

- Suite acumulada: 171/171 en 84.879 s. Tras añadir el caso de separador editorial, suite final de karaoke: 10/10 en 3.334 s (172 casos distintos en ambos conjuntos).
- Render real FFmpeg/libass: aumento de píxeles resaltados a mitad de palabra, pausa sin avance y reanudación en la siguiente. Los tiempos antiguos permanecen compatibles.
- Importación sin red: JSON genérico, Scribe y WhisperX; rechazo de hash diferente, tiempos ausentes/no revisados, texto modificado y solapamientos. El modo parcial explícito conserva pendientes.
- Editor: simulación DOM verifica marca, revisión, invalidación, guardado/recuperación y rechazo de borrador ajeno. Navegador físico pendiente.
- Piloto privado: borrador y editor generados y guardados sin publicar fuentes ni transcripciones; no contiene marcas observadas, no se declara alineación ni MP4 final.
- Evidencia: `tests/reports/studio-0.6.1-beta.1.json`. Gate sigue cerrado.


## Studio 0.6.2-beta.1 — alineación fonética local

- Regresión completa 189/189 en 79.467 s; 17 pruebas dirigidas a pronunciación, Viterbi CTC, límites, homogeneidad del reloj, rechazo de silencio y evidencia insuficiente, pesos faltantes, revisión y recuperación.
- Carga sintética: 11 110 frames / 924 fonemas / 196 palabras, 196 candidatos aceptados en 1.38 s y 42.8 MiB de RSS pico del proceso. Medición del algoritmo CTC con posteriores fabricados para prueba, **no** del modelo neuronal ni de precisión del canto.
- Fallo tras primer bloque: recuperación de bytes verificados, corrupción detectada y reconstrucción selectiva, reutilización completa sin instanciar productor. Prueba de transferencia ZIP y restauración del caché fonético incluida.
- Preflight de audio autorizado: 222.216 s decodificados (222.2192 s metadatos), 42 frases, 196 palabras, 924 fonemas candidatos, 12 bloques previstos. Diccionario privado de tres pronunciaciones provisionales; no se publican sus contenidos ni los medios.
- Modelo Wav2Vec2 español fijado por revisión y SHA-256 (SafeTensors); runtime y pesos no disponibles en ejecución. La inferencia real y exactitud del canto siguen pendientes. No se generaron tiempos reales ni video final; no se transmitió audio externamente.
- Evidencia: `tests/reports/studio-0.6.2-beta.1.json`. Mantener gate estable cerrado.

## Studio 0.6.3-beta.1 — operación local autónoma

- Regresión acumulada: 200/200 pruebas Python (88,029 s), 11 nuevas de guía acústica, gates, reloj y render simple. DOM simulado de karaoke (navegación por eventos), menú (13) y lección (11) exitosos; navegador real pendiente.
- Piloto real privado: 222,216 s PCM, 167 palabras y 739 fonemas léxicos; 1 069 eventos espectrales y 1 112 puntos RMS; reutilización exacta de guía, sin palabras con marcas. El análisis no reconoce voces ni determina fonemas del canto.
- Respaldo: guía sintética empaquetada en ZIP de checkpoints y restaurada con reutilización exacta. El análisis de señal usa un solo artefacto acotado, no afirma inferencia neuronal.
- Reloj: concatenación real de 32 segmentos sintéticos de siete fotogramas, 224 fotogramas decodificables y 30 FPS exactos.
- Ruta de una pasada: prueba dual preview con metadatos de rotación, marca y pista común; prueba acotada real de 1 s, Full HD horizontal y vertical, 30 fotogramas cada una, audio PCM idéntico y muestras visuales inspeccionadas. No se generaron nuevos montajes completos ni se pretende medir una aceleración determinada.
- Sin instalación de dependencias, descarga de pesos, proveedores ni cargos adicionales. La precisión de canto y aceptación estable siguen bloqueadas.
- Evidencia: `tests/reports/studio-0.6.3-beta.1.json`.

## Studio 0.6.4-beta.1 — transcripción híbrida y Academy

- Regresión completa: 216/216 pruebas Python, 98.404 segundos; 16 nuevas pruebas. La corrida final utiliza código congelado (la corrida inicial durante edición invalidó una firma de recuperación).
- Coincidencias inequívocas verificadas contra enumeración exhaustiva de secuencias binarias de hasta tres tokens; omisiones repetidas, tildes, conflictos entre backends, huella de audio y eventos acústicos orientativos.
- ASR: inventario SHA-256 sintético, rechazo de enlace simbólico y archivo adicional, simulación de trabajador, caché recuperada, corrupción reconstruida y timeout con estado paused. El runtime real no está instalado; el CLI devuelve error explícito y no escribe transcripción falsa.
- Academy: render FFmpeg de prueba en modo player idéntico al modo off por hash de fotogramas decodificados; distinto del modo burned. SRT, ASS, WebVTT y datos de palabras presentes. DOM simulado: 18 verificaciones de lección, 16 de menú y suite karaoke aprobada.
- Maestro musical autorizado: guía previa reutilizada con 1 069 eventos y 167 palabras sin marcas; no se realizó nueva inferencia neuronal ni render completo.
- Pendientes: pesos y runtime compatibles, evaluación de precisión, escucha, navegador real, piloto educativo y aceptación estable. Evidencia: `tests/reports/studio-0.6.4-beta.1.json`.

## Studio 0.6.5–0.9.0-rc.1 — ciclo local de producción

- 0.6.5: realce acústico del maestro autorizado exacto a 222.216 s (3,555,456 muestras a 16 kHz), fuente intacta. ASR por bloques y métricas probados con observaciones sintéticas; pesos ausentes.
- 0.6.6: 66 fotogramas por formato en una prueba dual de movimiento semántico; posición de capa y visibilidad verificadas numéricamente. Word-anchor requiere inicio/fin explícitos.
- 0.7: plantilla, evaluación ramificada, puntos interactivos, repaso y persistencia. DOM simulado, navegador real pendiente.
- 0.8: ZIP de candidato SCORM con video decodificado de nuevo, inventario XML/CRC y API simulada; xAPI offline, sin LRS. No certifica uso real en LMS.
- 0.9: mezcla 48 kHz con roles y ducking medido, mismo audio decodificado en salidas, máscara animada y recuperación de una cola de dos proyectos. Demo integral reproducible sintética de 195 frames/6.5 s por formato; inspección de cuatro fotogramas y ZIP SCORM verificado. No equivale a una lección narrada real.
- Dependencias de reconocimiento y separación neuronal ausentes. No se descargaron modelos, no se invocaron proveedores. Chromium no ejecutable; evaluación perceptual y piloto reales siguen pendientes.
- Regresión final acumulada: **238/238 pruebas Python**, 178.475 s, 22 nuevas desde 0.6.4. En una corrida anterior se detectó incompatibilidad con clips antiguos sin clave `blur`; se corrigió con valor por defecto, se reprodujeron los cuatro casos de recuperación y se repitió la suite completa con código congelado. Cinco suites DOM simuladas de Studio aprobadas (menú, karaoke, lección, aprendizaje y API SCORM).
- Evidencia: `tests/reports/studio-0.9.0-rc.1.json`. Matriz: 44 aprobados, 12 pendientes. Gate estable cerrado; Windows todavía no iniciado.
