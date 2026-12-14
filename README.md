# ArturDevs CODE ART Direct

**Una instrucción, ilustraciones informativas originales, dos videos.**

Direct 0.5.1 — Editorial Cinema. Metodología audiovisual experimental que desarrolla el lenguaje visual a partir del guion, no de una biblioteca de escenas preestablecidas.

## Uso

1. Leer [SKILL.md](SKILL.md) y [guía artística](references/GENERATIVE-CINEMA.md).
2. Solicitar un videoclip informativo o publicitario mediante una instrucción breve.
3. Generar imágenes originales por plano en ambos formatos, guion y narración. Incluir al menos un personaje generado para el contenido, visible en ambos formatos, sin exigir su presencia en cada escena. Si se solicita Ahtziri, incluirla y leer antes de generar [su ficha facial JSON](characters/ahtziri.json) como única referencia persistente. No usar antiguas locaciones ni articulaciones.
4. Revisar y aprobar las ilustraciones; adjuntar la narración si hace falta, conforme al [protocolo](references/AUDIO-HANDOFF.md).
5. Componer y sincronizar las escenas con el audio. Entregar MP4 horizontal 1920×1080 y vertical 1080×1920, 30 FPS por defecto, con control de calidad.

## Validación visual

Python 3.10+ y Pillow:
```sh
python tools/visual_gate.py manifest.json --assets assets
python -m unittest discover -s tests -v
```
Consultar el [manifiesto de ejemplo](examples/visual-manifest.json). La validación estructural no sustituye la revisión humana.

## Distribución

La publicación activa contiene instrucciones, una ficha textual de identidad, contrato visual y pruebas; no distribuye imágenes históricas, locaciones, rigs ni el motor rc.25. Los paquetes experimentales anteriores son históricos y no son fuentes de activos para el flujo vigente. No constituye un modelo entrenado ni instala herramientas. La producción requiere un anfitrión con generador de imágenes y renderizador compatible. No se declara versión estable.

[Historial](CHANGELOG.md) · [QA](QA.md) · [Seguridad](SECURITY.md)
