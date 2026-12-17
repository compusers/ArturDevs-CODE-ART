# ArturDevs CODE ART Direct

**Una instrucción, ilustraciones informativas originales, dos videos.**

Direct 1.0.0-rc.1 — Motion Cinema. Candidato de metodología audiovisual que desarrolla el lenguaje visual a partir del guion, no de una biblioteca de escenas preestablecidas.

## Uso

1. Leer [SKILL.md](SKILL.md) y [guía artística](references/GENERATIVE-CINEMA.md), [reglas de reparto](references/CASTING.md) [dirección de estilo](references/STYLE-DIRECTION.md) y [marca y teaser](references/BRANDING-TEASER.md).
2. Solicitar un videoclip informativo o publicitario mediante una instrucción breve.
3. Aplicar el estilo solicitado (caricatura, realista, cinematográfico, vintage u otro), consultando el [catálogo](styles/catalog.json). Generar imágenes originales por plano en ambos formatos, guion y narración. Incluir al menos un personaje generado para el contenido, visible en ambos formatos, sin exigir su presencia en cada escena. Consultar las fichas faciales de [Ahtziri](characters/ahtziri.json) y [Arturo](characters/arturo.json) cuando se soliciten por nombre o se elijan como personajes femenino y masculino. En grupos de personas, incluir ambos cuando sea viable y generar personajes secundarios distintos. No usar antiguas locaciones ni articulaciones.
4. Con narración válida adjunta desde la solicitud inicial, revisar internamente las ilustraciones y renderizar directamente sin aprobación previa. Sin audio inicial, revisar y aprobar el arte y adjuntar la narración si hace falta, conforme al [protocolo](references/AUDIO-HANDOFF.md). Respetar una petición expresa de revisión previa.
5. Componer y sincronizar escenas, incluir isotipo oficial adaptativo por defecto (omitir si se pide «sin marca de agua») y comenzar con portada teaser visible desde el primer fotograma. Entregar MP4 horizontal 1920×1080 y vertical 1080×1920, 30 FPS por defecto, y una portada PNG/JPG por formato. Verificar la apertura y marca; la miniatura de galería depende del reproductor.

## Validación visual

Python 3.10+ y Pillow:
```sh
python tools/visual_gate.py manifest.json --assets assets
python -m unittest discover -s tests -v
```
Consultar el [manifiesto de ejemplo](examples/visual-manifest.json). La validación estructural no sustituye la revisión humana.

## Distribución

La publicación activa contiene instrucciones, dos fichas textuales de identidad, activos oficiales de marca SVG/JSON, contrato visual y pruebas; no distribuye imágenes históricas, locaciones, rigs ni el motor rc.25. Los paquetes experimentales anteriores son históricos y no son fuentes de activos para el flujo vigente. No constituye un modelo entrenado ni instala herramientas. La producción requiere un anfitrión con generador de imágenes y renderizador compatible. No se declara versión estable.

[Historial](CHANGELOG.md) · [QA](QA.md) · [Seguridad](SECURITY.md)

## Motion Cinema
Consultar [composición multicapa](references/MOTION-CINEMA.md). El compositor local permite pistas independientes de posición, escala, rotación de objetos, opacidad y resplandor, con partículas deterministas. Genera segmentos visuales sin audio y su primer fotograma. El flujo profesional debe integrar arte, marca, teaser, subtítulos y mezcla final según SKILL.md. No es un motor esquelético ni un generador de video neuronal.

## Módulos 0.9.1–0.9.4
Subtítulos dinámicos (`tools/captions.py`), datos animados (`tools/data_motion.py`), cámara 2.5D (`tools/parallax.py`) e interfaces y flujos (`tools/concept_motion.py`). `motion_render.render` admite composición adicional RGB por callback desde Python. Consultar contratos y límites en [MOTION-CINEMA.md](references/MOTION-CINEMA.md). Las exportaciones de prueba visuales no sustituyen la validación de una producción narrada.

## Seamless Loop — 0.9.5

Aplicar [references/SEAMLESS-LOOP.md](references/SEAMLESS-LOOP.md) desde el guion en piezas diseñadas para repetición social; preferir match-cut narrativo y visual, permitir desactivarlo cuando el cierre requiera autonomía. No forzar loops ni alterar el reloj, las palabras, los subtítulos, las reglas de marca, las portadas o la revisión. Verificar la unión final de cada formato en tres ciclos, incluidos audio y texto. Las métricas técnicas no sustituyen revisión audiovisual. Consultar [ROADMAP.md](ROADMAP.md) para las puertas de estabilidad.

## Candidato 1.0.0-rc.1

La matriz [release/acceptance.json](release/acceptance.json) y el comando `python tools/release_gate.py` mantienen bloqueada la promoción estable mientras existan criterios pendientes. El código comprueba estado y presencia de evidencia, no certifica autenticidad ni reemplaza revisión humana. La evidencia sintética Full HD de 0.9.5 no sustituye una producción narrada integral.
