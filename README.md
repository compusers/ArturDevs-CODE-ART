# ArturDevs CODE ART Direct

**Una instrucción, imágenes aprobadas, dos videos.**

Direct 0.4.0 — Generative Cinema. Metodología audiovisual experimental con generación neuronal de escenas como punto de partida y composición programática como etapa posterior.

## Uso

1. Leer [SKILL.md](SKILL.md) y [guía visual](references/GENERATIVE-CINEMA.md).
2. Solicitar un videoclip mediante una instrucción breve.
3. La IA desarrolla guion, poses completas, ilustraciones por plano en horizontal y vertical y narración de ElevenLabs. Presenta imágenes reales y enlaces de audio.
4. Aprobar imágenes y adjuntar la pista si la transferencia automática no está disponible ([protocolo](references/AUDIO-HANDOFF.md)).
5. Validar activos, sincronizar escenas y exportar dos MP4 independientes (1920×1080 y 1080×1920, 30 FPS por defecto). No usar iconos o rigs de personaje como sustitutos de la ilustración solicitada.

## Validación visual
Python 3.10+ y Pillow:
```sh
python tools/visual_gate.py manifest.json --assets assets
python -m unittest discover -s tests -v
```
Consultar [ejemplo de manifiesto](examples/visual-manifest.json). La aprobación humana y revisión artística siguen siendo necesarias.

## Distribución
Este repositorio contiene la metodología ligera, su guía de arte y el validador visual. El motor completo rc.25 y biblioteca privada de activos no se encuentran publicados. El render puede usar un compositor compatible que consuma los activos aprobados; el generador neuronal depende del anfitrión. No es un modelo entrenado ni instala herramientas. La distribución completa de Direct 0.3.0 es un paquete separado. No se declara una versión estable. El informe [QA](QA.md) distingue pruebas históricas y actuales.

[Historial](CHANGELOG.md) · [Seguridad](SECURITY.md)
