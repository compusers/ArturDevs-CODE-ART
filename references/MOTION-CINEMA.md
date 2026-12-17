# Motion Cinema — composición multicapa

## Dirección semántica
Seleccionar por plano la técnica que explique mejor la narración: Generative Cinema (ilustración neuronal), Layered Motion (capas con acciones independientes), Data Motion (cifras y comparaciones), Concept Motion (metáforas de procesos), Interface Motion (demostraciones de software). Combinar modalidades sin cambiar accidentalmente la estética pedida. No reproducir activos, guiones, marcas o diseños de terceros. Desde 0.9.4 existen primitivas reutilizables iniciales para las modalidades; no constituyen motores especializados completos.

El movimiento debe expresar una causa, transformación, relación, cantidad o recorrido. Diseñar una composición original por formato. Separar fondo, objetos, información, efectos, personaje completo cuando corresponda, subtítulos y marca. Generar arte neuronal y capas transparentes originales cuando corresponda; no reducir una producción ilustrada a iconos genéricos. No deformar el cuerpo, usar rigs ni animar articulaciones. Para un tema informativo, un objeto antropomorfizado generado puede cumplir la función de personaje si aporta valor narrativo; si el usuario pide personas o un personaje humano, respetar el reparto y fichas correspondientes. Mantener el reparto configurado (por defecto un personaje, cero si se selecciona); verificar cada formato. Un objeto inanimado sin caracterización no cuenta por sí solo como personaje.

## Compositor 0.9.0
`tools/motion.py` ofrece un motor RGBA determinista: pila de capas en orden posterior a anterior, ventanas temporales, posición normalizada del centro, escala uniforme, rotación de objetos, opacidad, resplandor e interpolación smoothstep. `particles(asset, seed, count, start, end)` produce un estallido de hasta 32 sprites independientes. No es un simulador físico ni un generador neuronal. Usar rotación de elementos gráficos, nunca para deformar personas.

Cada composición contiene size [ancho,alto], fps (24/25/30), frames, assets (identificador a path relativo y SHA-256), layers (asset, width como fracción del ancho, start/end en segundos, tracks). Tracks admitidos: x, y, scale, rotation, opacity, glow; cada uno contiene pares [segundo, valor] ordenados. Valores sin track: x/y=.5, scale=1, rotation=0, opacity=1, glow=0. La capa se dibuja en [start,end), y los valores se conservan fuera del intervalo de sus keyframes. El reloj es index/fps; no se estira el arte. Límite de 120 segundos por composición, 64 activos, 96 capas, 128 keyframes por propiedad, resolución de hasta 1920×1080 o 1080×1920 (máximo 2.073.600 píxeles), presupuesto de imagen y hashes. Generar en segmentos si hace falta.

Python 3.10+, Pillow y FFmpeg con libx264:
```sh
python -m unittest discover -s tests -v
python tools/motion_render.py motion.json --assets assets --output clip.mp4
```

El comando renderiza un **segmento visual sin audio**, exporta un PNG del fotograma inicial, y comprueba decodificación completa. Es un componente de bajo nivel: no reemplaza visual_gate.py, la aprobación requerida, la generación neuronal, el diseño de portada, ni verifica sincronización o autenticidad de la revisión. El coordinador debe validar el manifiesto visual y todos los activos/layers nuevos, conservar sus hashes y comprobar el arte y la semántica antes de renderizar. Aplicar la modalidad directa configurada/con audio inicial válido o la aprobación agrupada en supervisado. Crear la capa oficial de marca desde el SVG autorizado, elegir posición/escala por plano y omitirla cuando se solicite sin marca. Mantener apertura visible desde t=0 y teaser cuando se habilite. El compositor no agrega el logo automáticamente; declararlo como capa en cada composición cuando corresponda. Diseñar subtítulos y audio en el reloj maestro; ensamblar segmentos y multiplexar la misma mezcla original en ambos formatos con FFmpeg, comprobar duración y decodificación. No presentar una exportación silenciosa como producción narrada final.

## Control de calidad
Revisar fotogramas intermedios, continuidad de posiciones, legibilidad y ausencia de superposiciones. Una escena completa que solo hace zoom no demuestra movimiento multicapa. No declarar lip-sync, animación corporal continua o 3D real por transformar sprites. Evitar cortes negros, incluir teaser y validar el MP4 final según BRANDING-TEASER.md. Los fixtures técnicos pueden ser gráficos sintéticos, no son ejemplos comerciales ni evidencia de generación neuronal.

## Roadmap
0.9.1–0.9.4: módulos iniciales implementados; 0.9.5: Seamless Loop y validación técnica comparativa; producción integral narrada pendiente. 1.0.0 condicionada a las puertas de ROADMAP.md.

## 0.9.1
`Captions(cues, duration, mode)` consume grupos `words` con text/start/end y emphasis opcional. Intervalos ordenados sin solapamientos; tiempos en segundos del reloj maestro. `draw(frame,t,font,y,accent)` devuelve RGB con hasta tres líneas y resaltado de palabra activa en karaoke o términos elegidos en emphasis. Sin alineación fiable, emplear subtítulos por frase con tiempos verificados, sin presentar tiempos estimados como fonéticos. El módulo no transcribe ni solicita audio externo.

## 0.9.2 — Data Motion
`data_motion.panel(frame, box, font, t, series, maximum, kind, unit, color)` dibuja bars (1–8 series), progress o counter (una serie). Cada serie incluye label y keys [[segundo,valor],...]. Escala explícita, sin truncar barras fuera de rango; números mostrados redondeados a enteros. Registrar fuentes y unidades; diferenciar valores reales de simulaciones e interpolación visual. No inventar estadísticas.

## 0.9.3 — Depth & Camera
El manifiesto admite camera con tracks x, y y zoom y depth opcional por capa (0 a 1). La profundidad modula paneo y zoom en tiempo real. Las capas sin depth permanecen en espacio de pantalla, incluidos subtítulos y marca. Mantener márgenes del fondo y comprobar que el movimiento no revele bordes vacíos. Es una proyección de planos 2.5D, no reconstrucción 3D, oclusión automática ni perspectiva física completa.

## 0.9.4 — Interface & Concept Motion
`concept_motion.overlay(frame, box, font, t, kind, spec)` admite toggle (label y keys de 0 a 1) y flow (nodes de 2 a 5, rate, count). Representa estados y desplazamiento de paquetes, no interfaces reales. El renderizador `motion_render.render(spec, root, output, decorate=None)` admite un callback Python de confianza `decorate(im,t)` que combina subtítulos, paneles e interfaces y debe devolver RGB de igual dimensión; no ejecutar código de manifiestos externos. El PNG se obtiene del fotograma inicial decorado. El compositor no añade automáticamente audio, logotipo, arte neuronal o guion. Validar y multiplexar la narración de forma externa según metodología.

## 0.9.5 — Seamless Loop
Consultar [SEAMLESS-LOOP.md](SEAMLESS-LOOP.md). El manifiesto acepta `loop` opcional, aplicado antes de `decorate` y sin modificar el reloj ni audio. El renderizador devuelve un reporte de continuidad de la base visual y conserva el PNG del primer fotograma realmente enviado al codificador. El QA de exportación final `tools/media_qa.py` mide la unión codificada y valida reloj, audio común, apertura y decodificación de ambas salidas Full HD.
