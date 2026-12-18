# ADR — Preparación local autónoma y reloj de concatenación

Estado: candidato · Studio 0.6.3-beta.1

## Contexto

La inferencia neuronal depende de un modelo acústico y runtimes opcionales, no garantizados en el entorno de producción. La alineación temporal sin evidencia acústica por palabra no es verificable, especialmente con canto y acompañamiento. El render anterior codificaba dos veces incluso tomas musicales simples; el redondeo de duraciones por corte acumulaba desviaciones del reloj de 90 kHz.

## Decisión

- Mantener la alineación CTC y los gates de procedencia, hash, texto y escucha. Preparar automáticamente una guía de energía y flujo espectral con NumPy y FFmpeg, sin asignar eventos a vocablos cuando no hay red acústica. La salida deliberadamente no es un subtítulo utilizable hasta la revisión.
- No instalar componentes, enviar audio, gestionar credenciales ni realizar llamadas pagadas. Cuando el modelo fijado esté disponible, ejecutar el worker acotado y conservar checkpoints. En fallos iniciados, no ocultar errores con una degradación automática.
- Conservar caché por fuente y algoritmo, archivo atómico y verificación de artefactos. Mantener el directorio de checkpoints compatible con los bundles.
- Compensar el reloj de concatenación mediante redondeo de fronteras acumuladas. Mantener la resolución, codec, audio común y control de fotogramas.
- Elegir una única generación de vídeo para bases musicales simples; las transiciones, los subtítulos y demás efectos conservan la ruta probada.
- No promover a estable sin completar las puertas de calidad, incluida la precisión de canto real.

## Reversibilidad

Revertir el commit candidato en la rama Studio, sin modificar Direct ni reescribir historial. El schema EDL y los borradores existentes siguen siendo compatibles. Los archivos privados permanecen fuera del repositorio; se requiere revisar de nuevo artefactos al cambiar la versión.
