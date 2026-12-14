# ArturDevs CODE ART Direct

**Una carpeta, una instrucción, dos videos.**

Metodología audiovisual experimental **0.3.0**. Motor de referencia: 1.0.0-rc.25. La IA interpreta instrucciones naturales, selecciona herramientas y desarrolla guion, dirección artística, animación, narración, subtítulos, sonido, renderizado y control de calidad.

## Uso

1. Leer [SKILL.md](SKILL.md) o adjuntarlo a una conversación compatible con ejecución multimedia.
2. Solicitar una producción mediante una instrucción sencilla.
3. Generar una narración neuronal con ElevenLabs cuando exista acceso y autorización. Si la importación directa no está verificada, descargar las pistas y adjuntarlas a la misma conversación conforme al [protocolo](references/AUDIO-HANDOFF.md).
4. Validar los audios y producir dos composiciones independientes: horizontal 1920 × 1080 y vertical 1080 × 1920, 30 FPS por defecto, H.264/AAC. Compartir guion, reloj maestro y narración. Respetar solicitudes de un solo formato.

## Estado de distribución

Esta publicación contiene la metodología ligera Direct 0.3.0 y su protocolo de audio. La distribución completa de 412 archivos, incluidos el motor rc.25, los módulos de ejecución, las pruebas y la biblioteca de activos, debe incorporarse por separado. Los comandos que dependen de esos archivos no están disponibles en esta publicación parcial. No constituye una release estable ni un ejecutable autónomo.

El [informe QA](QA.md) documenta las pruebas de la distribución local completa, no de este árbol parcial. La transferencia automática de audio y la producción narrada dual en Full HD requieren validación integral.

No almacenar credenciales, URL firmadas, grabaciones privadas ni activos sin derechos de distribución. No se requiere GitHub Actions.

## Historial

- [Evidencia inicial rc.1](docs/history/rc.1-README.md)
- [CHANGELOG.md](CHANGELOG.md)
