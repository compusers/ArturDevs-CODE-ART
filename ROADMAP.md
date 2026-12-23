# Roadmap Motion Cinema

| Versión | Alcance | Estado |
|---|---|---|
| 0.9.0 | Compositor multicapa y efectos | Publicado, pruebas técnicas |
| 0.9.1 | Subtítulos dinámicos | Publicado, pruebas técnicas |
| 0.9.2 | Data Motion | Publicado, pruebas técnicas |
| 0.9.3 | Perspectiva 2.5D | Publicado, pruebas técnicas |
| 0.9.4 | Interface & Concept Motion | Publicado, pruebas técnicas |
| 0.9.5 | Seamless Loop, QA de exportación y comparación audiovisual | Implementado; producción promocional real completada en rc.1 |
| 1.0.0-rc.1 | Candidato, matriz y validador de promoción | Validación técnica aprobada; pendiente validación perceptual integral |
| 1.0.0-rc.2 | Configuración adaptativa, presets, estado/idempotencia, revisión unificada y schema 2 | Candidato; validar integración en chat independiente |
| 1.0.0 | Estable | Bloqueada hasta completar la matriz de aceptación |
| 1.1.0 | Perfiles persistentes multi-proyecto y reutilización controlada | Propuesto; después de estable |

## Puertas para estabilidad

- Suite acumulada, contratos de visual_gate, loop y QA de exportación, sin fallos.
- Full HD horizontal y vertical, H.264/AAC, 30 FPS, reloj exacto, misma mezcla PCM, decodificación íntegra, portadas y marca; prueba técnica reproducible.
- Una nueva producción informativa o promocional integral con arte neuronal original por plano y formato, personaje requerido, guion verificado, voz utilizable y sincronización real. Documentar aprobación/revisión según el flujo.
- Revisar tres ciclos consecutivos de cada formato final con audio y subtítulos: escena inicial/final, movimiento, estética, legibilidad, continuidad semántica y sonora, marca y CTA.
- Prueba independiente de activación desde un chat nuevo: prompt completo sin menú, prompt incompleto con un único menú, reanudación sin duplicar, respeto de selección y recuperación de MP4/portadas. Un fixture sintético nunca sustituye la producción integral.
- No etiquetar estable hasta obtener evidencia y aceptación; la plataforma social puede probarse con publicación autorizada, sin prometer reproducción sin pausa a terceros.

Ejecutar `python tools/release_gate.py`: código 1 mientras haya bloqueos y código 0 solo cuando todos los criterios requeridos estén documentados como aprobados. La promoción sigue requiriendo revisión de evidencia real y aceptación del mantenedor. No alterar estados sin pruebas.

## Roadmap paralelo — CODE ART STUDIO

| Hito | Alcance | Estado |
|---|---|---|
| Studio 0.1 | Ingesta local, EDL, preflight, encuadre y montaje no destructivo | Laboratorio implementado |
| Studio 0.2 | Presets color, LUT, corrección, transiciones, overlays y desenfoque manual | Laboratorio implementado |
| Studio 0.3 | Audio maestro, audio fuente, candidatos de onsets/escenas/silencio, subtítulos y karaoke con tiempos aportados | Implementación inicial |
| Studio 0.4-alpha.1 | Reproductor Academy, capítulos y cuestionarios, salidas y QA | Candidato; navegador pendiente |
| Studio 0.5.0-alpha.1 | Render segmentado, recuperación, alineación a tiempos observados, karaoke opcional y marca visible | Candidato; piloto musical y navegador pendientes |
| Studio 0.5.1-alpha.1 | Resiliencia, actividad, timeout, pausa y normalización elegible por bloques | Candidato |
| Studio 0.5.2-alpha.1 | Reloj musical y reutilización por dependencia | Candidato |
| Studio 0.5.3-alpha.1 | Gestión de producción y transferencia privada | Candidato |
| Studio 0.6.0-beta.1 | Validación integrada, portabilidad y gates | Beta candidata; 162 pruebas, preflight musical real; revisión de canto y navegador pendientes |
| Studio 0.6.1-beta.1 | Alineación revisable, importación local y barrido por palabra | Beta candidata; precisión de canto real y prueba de navegador pendientes |
| Studio 0.6.2-beta.1 | Alineación fonética local, inferencia por bloques y revisión de candidatos | Beta candidata; inferencia con pesos y precisión de canto pendientes |
| Studio 0.6.3-beta.1 | Preparación local automática, guía acústica, reloj exacto y render simple de una pasada | Beta candidata; marcas de canto reales y navegador pendientes |
| Studio 0.6.4-beta.1 | ASR local verificable, conciliación CTC/ASR, transcripción interactiva y subtítulos opcionales | Beta candidata; inferencia real pendiente |
| Studio 0.6.5-beta.1 | Aislamiento vocal offline opcional, comparación ASR/CTC, evaluación de precisión y recuperación por bloques ASR | Candidato; ASR por bloques, realce nativo y métricas probados; separación neuronal y corpus pendientes |
| Studio 0.6.6-beta.1 | Línea temporal semántica, títulos, contadores y capas PNG animadas | Candidato; render dual sintético verificado; edición 3D y puntos interactivos en hitos siguientes |
| Studio 0.7.0-beta.1 | Plantillas didácticas, evaluación ramificada, puntos interactivos y progreso local | Candidato; DOM simulado; navegador y piloto pendientes |
| Studio 0.8.0-beta.1 | Exportación LMS candidata SCORM 1.2, xAPI offline y progreso por versión | Candidato; ZIP real y API simulada; LMS/LRS real pendiente |
| Studio 0.9.0-rc.1 | Mezcla por pistas, máscaras con keyframes, cola recuperable y prueba local integral | Candidato; gate estable pendiente |
| Studio 1.0 | Estabilidad y aceptación real | Bloqueada por gates |

Los hitos iniciales forman un único candidato versionado; no se publican versiones que no hayan sido verificadas. Mantener Direct main sin modificación hasta promoción autorizada. Consultar references/STUDIO.md y studio/acceptance.json.

## Fase posterior: Studio Windows

Tras aceptar el núcleo estable, construir interfaz de escritorio separada con binarios de FFmpeg revisados, timeline multipista no destructiva, biblioteca, proxy media, keyframes, FX/filtros/transiciones, render en segundo plano, historial y recuperación. Validar primero en Windows; no declarar instalador sin compilación y prueba del entorno objetivo.

## Ampliación candidata: Stock Media y Geo Motion (costo incremental cero)
| Versión Studio | Entregable |
|---|---|
| 0.10.0-alpha.1 | Catálogo y licencias, importación local y orientación estricta |
| 0.10.0-alpha.2 | Adaptadores oficiales Pixabay/Pexels con transporte y caché acotados |
| 0.10.0-alpha.3 | Selección asistida de fragmentos y reloj musical |
| 0.10.0-alpha.4 | Cartografía animada local 2D |
| 0.10.0-alpha.5 | Cámara, relieve y extrusión local |
| 0.10.0-beta.1 | Integración, recuperación, regresión y evidencia candidata |
La aceptación estable mantiene todos los gates previos; sin fase Windows ni promoción automática.

### 3D local
0.11 Blender, geometría, cámara y despiece. 0.12 biela, planos, etiquetas y señales. 0.13 péndulo y telemetría. 0.14 laboratorio HTML y recuperación por bloques. Pendientes de producción: simulación general de ensamblajes, CAD, validación visual de navegador y piloto de larga duración Full HD.
