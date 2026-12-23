# Studio 0.9.0-rc.1

## Studio 0.10.0-beta.1

- Integración de catálogo y Geo, configuración, recuperación y regresión
- Evidencia: 134 pruebas Studio + 121 Direct, 15 pruebas dirigidas finales y cinco suites DOM simuladas; piloto geográfico real en Full HD horizontal y vertical. Ver tests/reports/studio-0.10.0-beta.1.json.

## Studio 0.10.0-alpha.5

- Cámara perspectiva 3D, alturas explícitas y malla de relieve local con huella y licencias
- Evidencia: 3/3 pruebas Geo acumuladas; render H.264 real de perspectiva y malla sintética, interpolación de elevación y rechazo de fuente alterada.

## Studio 0.10.0-alpha.4

- GeoJSON local, cámara 2D, rutas, etiquetas y créditos; render recuperable
- Evidencia: 2/2 pruebas Geo; MP4 de 15 fotogramas en ambas orientaciones, ingestión de salida y 4 checkpoints reutilizados con hash idéntico; datos sintéticos.

## Studio 0.10.0-alpha.3

- Selección léxica, candidatos de escena, reloj y aprobación EDL
- Evidencia: 10/10 pruebas acumuladas; selección por aspecto y clips reales sintéticos, análisis de escenas FFmpeg, reloj de onsets simulado y rechazo de propuestas sin coincidencias.

## Studio 0.10.0-alpha.2

- Adaptadores opt-in Pixabay/Pexels; caché, límites y validación CDN
- Evidencia: 8/8 pruebas acumuladas de Stock; respuestas API y transporte simulados, importación MP4 real, caché y rechazo de permisos/URL. Sin claves configuradas.

## Studio 0.10.0-alpha.1

- Catálogo, licencias, orientación y créditos visibles
- Evidencia: 5/5 pruebas locales; importación, rechazo de licencias, orientación rotada, píxeles de crédito en MP4 y restauración ZIP con hash idéntico.

- Candidato local: mezcla por pistas, ducking, máscaras animadas y producción secuencial recuperable.

# Studio 0.8.0-beta.1

- Empaquetado LMS candidato SCORM 1.2, adaptador local y conversión xAPI offline.

# Studio 0.7.0-beta.1

- Academy: puntos de interés, repaso, ramificación protegida, objetivos, plantillas y progreso local versionado.

# Studio 0.6.6-beta.1

- Escenas semánticas con tipografía animada, contadores de datos y capas PNG con movimiento independiente.

# Studio 0.6.5-beta.1

- ASR por bloques recuperables, realce acústico opcional y métricas de referencia.

# Studio 0.6.4-beta.1

- ASR local con manifiesto de integridad y recuperación de transcripción completa.
- Conciliación conservadora de guion, ASR y CTC; conflictos sin tiempos y evidencia acústica orientativa.
- Academy: transcripción buscable sincronizada, salto con gate de quiz, subtítulos WebVTT opcionales y exportación sin incrustar.
- Regresiones de ambigüedad, integridad, caché, FFmpeg y DOM simulado.
- Candidato: inferencia real, escucha, navegador y piloto educativo pendientes.

# Studio 0.6.3-beta.1

- Preparación de karaoke offline automatizada: selección del backend fonético verificado o guía acústica multibanda sin pesos; eventos medidos sin asignación de palabras, caché recuperable, editor con navegación acústica y bloqueo intacto de subtítulos no revisados.
- Concatenación exacta por fronteras acumuladas; composición de base musical simple en una pasada H.264 por corte, manteniendo color, orientación y marca. Los montajes complejos conservan el flujo de dos etapas.

# Studio 0.6.2-beta.1

- Motor de pronunciación española, alineación forzada CTC y adaptador Wav2Vec2 local con pesos seguros verificados, retícula 20 ms, bloques recuperables y confidencia heurística. Preflight del maestro, diccionarios IPA, progreso y revisión humana por frase. Inferencia con pesos reales pendiente.

# Studio 0.6.1-beta.1

- Importador de marcas genéricas, Scribe y WhisperX sin llamadas externas; borrador local recuperable con revisión por frase; inicio y fin de palabra para barrido progresivo ASS, pausas precisas y gate por hash/texto/revisión. Conserva tiempos antiguos y opciones de desactivación.

# Studio 0.6.0-beta.1

- Candidato beta de validación: preflight del entorno, ASR local aislado y acotado, número esperado de artefactos, conservación de letra/transcripción y limpieza de temporales interrumpidos. Gate de estabilidad explícito; producción real y navegador requieren evidencia perceptual.

# Studio 0.5.3-alpha.1

- Gestor de proyectos privados, respaldo portable completo o solo checkpoints, restauración con hashes, publicación parcial por formato validado, ejecución idempotente y estado exportable HTML. El anfitrión conserva el ZIP fuera del entorno efímero.

# Studio 0.5.2-alpha.1

- Reconstrucción del reloj cuantizada a fotogramas con proporciones de clips, conservación del maestro nuevo, borrado de cues obsoletos y revisión explícita del montaje. Caché por dependencias y hashes validada al sustituir exclusivamente el audio.

# Studio 0.5.1-alpha.1

- Ejecución acotada con actividad estructurada, timeout y reintentos exclusivos de timeout; pausa reanudable entre artefactos. Normalización recuperable para cortes 30 FPS elegibles; conserva el método original para efectos dependientes del tiempo.

# Studio 0.5.0-alpha.1 — recuperación y letra musical

- Checkpoints persistentes por toma, segmento, audio común y salida validada; huella de fuentes/motor, escritura atómica, candado y comando status. Reanudación tras cierre sin volver a evaluar bytes intactos.
- Composición por intervalos de fotogramas y transiciones entre pares; reloj absoluto de subtítulos y normalización de rango de color.
- Alineación de letra a transcripción con tiempo por palabra y adaptador ASR local opcional (sin proveedor ni descarga); informe de faltantes, revisión antes de quemar karaoke.
- Menú HTML con apagado, frase, karaoke, tamaño, posición, opacidad y contraste de marca. Compatibilidad EDL schema 1.
- Gates candidatos mantienen pendiente la validación perceptual de una canción real y navegador. No promoción de Direct ni canal estable.

# Changelog

## 1.0.0-rc.2 — Configuración adaptativa

- Contrato normalizado, siete presets, menú condicionado, configuración directa, supervisada y asistida, CLI y HTML portátil.
- Estado por producción con ID de menú, confirmación idempotente, autorización y reserva de audio por alcance, recuperación de generación existente y revisión vinculada a hashes.
- Manifiesto visual schema 2: formatos seleccionados, reparto de 0 a 20, presentadores independientes de voz, validación de duración, visibilidad declarada y modo de revisión; schema 1 compatible.
- Portadas, watermark, narración, subtítulos, música, SFX, motion, loop y fuentes configurables; controles de calidad y permisos preservados.
- Evidencia de producción promocional rc.1; validación independiente y aprobación estable siguen pendientes.

## 1.0.0-rc.1 — Candidato de validación

- Matriz de aceptación y validador de promoción; bloqueos explícitos para arte neuronal, voz y sincronización, tres ciclos audiovisuales, activación independiente y aceptación del mantenedor.
- Conserva los módulos 0.9.0–0.9.5 y los resultados del laboratorio Full HD; no se declara versión estable.

## 0.9.5 — Seamless Loop y validación audiovisual (experimental)

- Cierre narrativo y visual circular opcional, match-cut diseñado y retorno por mezcla breve, antes de subtítulos y overlays.
- QA de exportación H.264/AAC, reloj y audio compartido, apertura y discontinuidad visual medible; laboratorio reproducible Full HD.
- Roadmap y puertas de estabilidad explícitas. La producción integral con voz y arte neuronal aún requiere aceptación.

## 0.9.4 — Interface & Concept Motion (experimental)

- Primitivas de interruptores y flujos de nodos animados; callback de composición para integrar datos y subtítulos con cámara y capas.
- Prueba integrada dual visual con isotipo oficial. No certifica producción narrada Full HD ni alineación de voz.

## 0.9.3 — Depth & Camera (experimental)

- Cámara 2.5D con profundidad por capa, paneo y zoom, y overlays independientes en pantalla.

## 0.9.2 — Data Motion (experimental)

- Contadores, barras comparativas y progreso con valores declarados, unidades y escalas verificables.

## 0.9.1 — Motion Cinema (experimental)

- Subtítulos por frase, karaoke y énfasis con marcas temporales aportadas; composición adaptable y controles de intervalos.

## 0.9.0 — Motion Cinema (experimental)

- Composición RGBA independiente por capas, seis propiedades animadas con interpolación suave, partículas deterministas y resplandor.
- Render local H.264 de segmentos visuales con PNG inicial y decodificación completa. Audio y controles editoriales se integran en el flujo de producción.
- Cinco modalidades creativas, manteniendo identidad, arte neuronal, ausencia de rigs, estilo, marca, teaser y entrega dual. Objetos antropomorfizados admisibles como personaje informativo cuando aporten valor.

## 0.8.0 — Identidad visual y teaser (experimental)

- Isotipo oficial blanco/plata SVG y JSON, marca de agua predeterminada y opción explícita sin marca.
- Composición adaptativa de posición, tamaño y opacidad según plano y formato; sin deformar el activo.
- Portadas teaser independientes y apertura visible desde t=0, sin alterar el reloj maestro.
- Entrega de portadas junto a MP4 y revisión de marca y primer fotograma. Se conserva el flujo directo con audio inicial.

## 0.7.1 — Producción directa con audio inicial

- Narración completa y válida adjunta a la solicitud inicial: generación de arte, revisión interna y render directo sin aprobación humana previa, salvo solicitud expresa.
- Se conserva la aprobación agrupada cuando no hay audio inicial o se entrega posteriormente.
- Nuevo estado de aprobación no requerida, manifiesto de ejemplo y controles estructurales del modo directo; no simula aprobación humana ni valida por sí mismo el audio.

## 0.7.0 — Editorial Cinema (experimental)

- Refinamiento descriptivo de la ficha de Ahtziri: contorno, mejillas, mentón, cejas, cabello y restricciones de continuidad facial.
- Catálogo de ocho estilos visuales y guía de selección por instrucción explícita, con combinaciones intencionales y estilos personalizados.
- Brief visual común y registro art_direction en el manifiesto, sin alterar el esquema técnico existente.
- Revisión perceptual de estilo e identidad antes de aprobar y renderizar. Se conservan reparto, narración y salida dual.

## 0.6.0 — Editorial Cinema (experimental)

- Actualización descriptiva de las facciones de Ahtziri y nueva ficha de Arturo a partir de referencias visuales, sin distribuir fotografías.
- Selección de reparto por nombre, preferencia masculino/femenino y grupos con personas distintas; inclusión de los perfiles registrados cuando sean compatibles.
- Registro de fichas consultadas y personajes visibles en el manifiesto. Se mantiene revisión perceptual, aprobación previa, ausencia de rigs y salida dual.

## 0.5.1 — Editorial Cinema (experimental)

- Presencia obligatoria de al menos un personaje generado para cada videoclip promocional, informativo o educativo, visible en cada formato solicitado.
- Identidad coherente entre planos y formatos, sin exigir un presentador fijo ni su aparición en todas las escenas.
- Lectura obligatoria de la ficha facial JSON de Ahtziri cuando se solicite ese personaje; no recuperar locaciones ni poses históricas.
- Revisión perceptual previa al render y metadatos ilustrativos de personajes en el manifiesto; sin modificar el validador estructural.

## 0.5.0 — Editorial Cinema (experimental)

- Dirección artística informativa y publicitaria determinada por el guion; nuevos activos generados para cada producción, sin reutilización de locaciones, imágenes o poses históricas.
- Ficha de facciones de Ahtziri en JSON sin fotografía ni plantilla gráfica; vestuario, pose, ambiente y estilo adaptables.
- Retirada de las referencias a escenarios fijos y del uso de rigs de personaje en las instrucciones activas.
- Mantiene aprobación visual, narración ElevenLabs, contrato estructural y salida dual de la versión anterior.

## 0.4.0 — Generative Cinema (experimental)

- Imágenes neuronales completas obligatorias por defecto, encuadres independientes y poses coherentes; rigs históricos optativos.
- Aprobación visual agrupada antes del render, incluso con audio adjunto.
- Guía artística, manifiesto y validador de integridad visual; sin sustitución silenciosa por iconos.
- Se conserva la transferencia ElevenLabs y la salida doble. La biblioteca histórica permanece fuera de la publicación ligera.

## 0.3.0 — Experimental

- Protocolo ElevenLabs: generación única y transferencia manual de audio cuando no se verifica la importación directa.
- Reanudación de la producción al recibir las pistas, sin regeneraciones innecesarias.
- Dos encuadres independientes con narración compartida.
- Publicación inicial de la metodología ligera; distribución completa rc.25 pendiente.

## 0.2.0 — Experimental

- Contrato de composición horizontal y vertical con reloj, audio y subtítulos compartidos.

## 0.1.0 — Experimental

- Metodología guiada por lenguaje natural y biblioteca técnica opcional.

## STUDIO 0.4.0-alpha.1 — candidato experimental
- Lista de decisiones de edición versionada, preflight de medios locales, hash de originales y entrega transaccional.
- Montaje multiformato, corrección de color, nueve presets, LUT, overlays, desenfoque fijo, velocidad y transiciones.
- Audio maestro común, procesamiento de audio fuente, SRT y ASS por frase/palabra, diagnóstico heurístico.
- Exportación de lecciones HTML5 con capítulos y cuestionarios; prueba real de navegador pendiente.
- Direct 1.0.0-rc.2 preservado; sin promoción estable ni nuevos servicios, cargos o flujos CI.

### Studio 0.11.0-alpha.1 · blender-bridge

blender bridge · pruebas en tests/test_three.py.

### Studio 0.11.0-alpha.2 · parametric-modeling

parametric modeling · pruebas en tests/test_three.py.

### Studio 0.11.0-alpha.3 · technical-camera

technical camera · pruebas en tests/test_three.py.

### Studio 0.11.0-beta.1 · exploded-view

exploded view · pruebas en tests/test_three.py.

### Studio 0.12.0-alpha.1 · mechanical-motion-and-floor-plans

mechanical motion and floor plans · pruebas en tests/test_three.py.

### Studio 0.12.0-alpha.2 · technical-overlay

technical overlay · pruebas en tests/test_three.py.

### Studio 0.12.0-beta.1 · signal-flow

signal flow · pruebas en tests/test_three.py.

### Studio 0.13.0-alpha.1 · pendulum-physics

pendulum physics · pruebas en tests/test_three.py.

### Studio 0.13.0-beta.1 · signed-telemetry

signed telemetry · pruebas en tests/test_three.py.

### Studio 0.14.0-alpha.1 · academy-interactive

academy interactive · pruebas en tests/test_three.py.

### Studio 0.14.0-beta.1 · render-optimization

render optimization · pruebas en tests/test_three.py.
