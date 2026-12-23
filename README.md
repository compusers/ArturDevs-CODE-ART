# ArturDevs CODE ART Direct

## CODE ART STUDIO — modalidad candidata
Para solicitudes de edición o posproducción sobre grabaciones aportadas activar [STUDIO](references/STUDIO.md) antes de aplicar el flujo Direct. Usar su EDL y módulos locales; no sustituir grabaciones por ilustraciones ni exigir reparto generado. Studio y Direct conservan contratos separados; las reglas de integridad, costos, revisión y marca siguen aplicando. Versión Studio 0.14.0-beta.1, no estable.


**Una instrucción, configuración adaptativa, ilustraciones originales y video.**

Direct 1.0.0-rc.2 — Motion Cinema. Candidato de metodología audiovisual que desarrolla el lenguaje visual a partir del guion, no de una biblioteca de escenas preestablecidas.

## Uso

Activar mediante «Utilizando CODE ART…». Consultar [SKILL.md](SKILL.md) y [configuración de producción](references/PRODUCTION-CONFIG.md). Un prompt completo activa directo con revisión interna; un prompt incompleto presenta un menú agrupado de pendientes; «revisión previa» mantiene aprobación humana. Seleccionar preset o controles de voz, personajes/presentadores (incluido cero), marca, subtítulos, música, SFX, loop, portadas, fuentes, motion y formato. No pedir de nuevo decisiones ya confirmadas. No gastar créditos sin autorización aplicable.

```sh
python tools/configurator.py resolve examples/config-complete.json
python tools/configurator.py init examples/config-incomplete.json --state project-state/demo.json > menu.json
python tools/menu_html.py menu.json menu.html
```

Abrir menu.html localmente y descargar las respuestas JSON; reanudar mediante el CLI descrito en la referencia. El formulario no genera medios ni inicia pagos. El anfitrión conversacional interpreta lenguaje natural, presenta el menú cuando procede y ejecuta herramientas reales; no se instala una interfaz nativa ni se altera la aplicación ChatGPT automáticamente.

Mantener arte neuronal original en los encuadres independientes solicitados (1920×1080 y/o 1080×1920), reloj y audio comunes, 30 FPS por defecto. Consultar [CASTING](references/CASTING.md), [estilo](references/STYLE-DIRECTION.md), [marca/portadas](references/BRANDING-TEASER.md) y [audio](references/AUDIO-HANDOFF.md). La entrega comprende los MP4 y, cuando se habiliten, las portadas y fuentes; validar archivos reales.

## Validación visual

Python 3.10+ y Pillow:
```sh
python tools/visual_gate.py manifest.json --assets assets
python -m unittest discover -s tests -v
```
Consultar el [manifiesto legacy](examples/visual-manifest.json) y el contrato de schema 2 en [PRODUCTION-CONFIG](references/PRODUCTION-CONFIG.md). La validación estructural no sustituye la revisión humana.

## Distribución

La publicación activa contiene instrucciones, dos fichas textuales de identidad, activos oficiales de marca SVG/JSON, contrato visual y pruebas; no distribuye imágenes históricas, locaciones, rigs ni el motor rc.25. Los paquetes experimentales anteriores son históricos y no son fuentes de activos para el flujo vigente. No constituye un modelo entrenado ni instala herramientas. La producción requiere un anfitrión con generador de imágenes y renderizador compatible. No se declara versión estable.

[Historial](CHANGELOG.md) · [QA](QA.md) · [Seguridad](SECURITY.md)

## Motion Cinema
Consultar [composición multicapa](references/MOTION-CINEMA.md). El compositor local permite pistas independientes de posición, escala, rotación de objetos, opacidad y resplandor, con partículas deterministas. Genera segmentos visuales sin audio y su primer fotograma. El flujo profesional debe integrar arte, marca, teaser, subtítulos y mezcla final según SKILL.md. No es un motor esquelético ni un generador de video neuronal.

## Módulos 0.9.1–0.9.4
Subtítulos dinámicos (`tools/captions.py`), datos animados (`tools/data_motion.py`), cámara 2.5D (`tools/parallax.py`) e interfaces y flujos (`tools/concept_motion.py`). `motion_render.render` admite composición adicional RGB por callback desde Python. Consultar contratos y límites en [MOTION-CINEMA.md](references/MOTION-CINEMA.md). Las exportaciones de prueba visuales no sustituyen la validación de una producción narrada.

## Seamless Loop — 0.9.5

Aplicar [references/SEAMLESS-LOOP.md](references/SEAMLESS-LOOP.md) desde el guion en piezas diseñadas para repetición social; preferir match-cut narrativo y visual, permitir desactivarlo cuando el cierre requiera autonomía. No forzar loops ni alterar el reloj, las palabras, los subtítulos, las reglas de marca, las portadas o la revisión. Verificar la unión final de cada formato en tres ciclos, incluidos audio y texto. Las métricas técnicas no sustituyen revisión audiovisual. Consultar [ROADMAP.md](ROADMAP.md) para las puertas de estabilidad.

## Candidato 1.0.0-rc.2

La matriz [release/acceptance.json](release/acceptance.json) y el comando `python tools/release_gate.py` mantienen bloqueada la promoción estable mientras existan criterios pendientes. El código comprueba estado y presencia de evidencia, no certifica autenticidad ni reemplaza revisión humana. La evidencia sintética Full HD de 0.9.5 no sustituye una producción narrada integral.

## Studio 0.5 — producción musical y recuperación

En la rama candidata `studio/pilot`, el render conserva fuentes normalizadas, audio común, segmentos finales y salidas verificadas mediante checkpoints SHA-256. Repetir el mismo comando después de una interrupción. `python -m studio menu` exporta un menú HTML local para configurar subtítulos, karaoke, marca y segmentos. `python -m studio align` alinea letra a palabras observadas en una transcripción temporizada; el ASR offline es opcional y no se instala automáticamente. Consultar [STUDIO](references/STUDIO.md). Direct main conserva su versión.

## Studio 0.6.2-beta.1 — gestión de producción

La rama `studio/pilot` ofrece el candidato beta con `reclock`, `project-init`, `project-revise`, `project-run`, `project-status`, `project-pack`, `project-restore` y `project-export`. Consultar [contrato Studio](references/STUDIO.md). Usar `doctor` para comprobar capacidades y `gate` para distinguir evidencia de pendientes. El anfitrión debe guardar y recuperar el ZIP en almacenamiento privado durable; el CLI no modifica ChatGPT ni sube medios. Direct main permanece inalterado. El candidato no es una publicación estable.

### Karaoke revisable

Importación de tiempos observados, borrador editable sin conexión, revisión por frase y barrido progresivo por palabra. Consultar [alineación karaoke](references/STUDIO.md). No se llama a proveedores ni se inventan tiempos.

### Motor fonético local

Alineación CTC español, modelo Wav2Vec2 SafeTensors fijado por SHA-256, inferencia segmentada offline y revisión karaoke. Usar `python -m studio doctor --phonetic-model RUTA` y `karaoke-phonetic-preflight`. Consultar [STUDIO](references/STUDIO.md) para preparar pesos, reanudar bloques y revisar candidatos.

## Studio 0.6.3-beta.1 — preparación local autónoma

`python -m studio karaoke-local maestro.mp3 letra.txt --output borrador.json --editor editor.html` selecciona el backend acústico disponible sin instalar ni llamar proveedores. Sin modelo neuronal verificado, produce una guía de eventos espectrales y actividad de señal; conserva las palabras sin marcar. Ver [STUDIO](references/STUDIO.md) para el uso, caché y límites. La ruta nativa de render simple evita una generación H.264 intermedia y usa concatenación con reloj exacto.

## Studio 0.6.4-beta.1 — ASR híbrido y Academy

El reconocimiento local opcional verifica inventario y huellas de pesos, conserva transcripciones recuperables y combina marcas observadas con CTC sin asignar repeticiones ambiguas. El reproductor Academy ofrece transcripción sincronizada, búsqueda, navegación protegida por evaluación y subtítulos opcionales no incrustados. Consultar [STUDIO](references/STUDIO.md). La inferencia neuronal real y la aceptación pedagógica siguen pendientes.

## Studio 0.6.5-beta.1

ASR por bloques recuperables, realce acústico opcional y métricas de referencia. Consultar [STUDIO](references/STUDIO.md).

## Studio 0.6.6-beta.1

Escenas semánticas con tipografía animada, contadores de datos y capas PNG con movimiento independiente. Consultar [STUDIO](references/STUDIO.md).

## Studio 0.7.0-beta.1

Academy: puntos de interés, repaso, ramificación protegida, objetivos, plantillas y progreso local versionado. Consultar [STUDIO](references/STUDIO.md).

## Studio 0.8.0-beta.1

Empaquetado LMS candidato SCORM 1.2, adaptador local y conversión xAPI offline. Consultar [STUDIO](references/STUDIO.md).

## Studio 0.10.0-beta.1

Candidato local: catálogo de medios con licencia y SHA-256, búsqueda opcional gratuita de Pixabay/Pexels, selección editorial asistida, cartografía animada 2D/3D estilizada con checkpoint y EDL independiente por aspecto. Conserva mezcla por pistas, ducking, máscaras animadas y producción secuencial recuperable. Consultar [STUDIO](references/STUDIO.md) y la [decisión de arquitectura](docs/decisions/studio-stock-geo.md).

## CODE ART STUDIO 3D
Activación «Utilizando CODE ART STUDIO 3D». [Guía de escenas, planos y render por tramos](references/TECHNICAL-3D.md). Módulo experimental en studio/pilot.
