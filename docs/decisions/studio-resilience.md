# ADR — continuidad de producción Studio

## Contexto y objetivo
El render de una canción completa requiere varias operaciones costosas. La persistencia local de 0.5 permite reutilizar artefactos intactos, pero no garantiza actividad durante FFmpeg ni recuperación cuando el anfitrión pierde su espacio.

## Decisión
Mantener Python/FFmpeg, EDL schema 1 y rama candidata; evitar servicios remotos y dependencias nuevas. Incorporar actividad estructurada con timeout por comando, pausa por presupuesto entre artefactos y reintentos limitados a timeout. Dividir la normalización únicamente para cortes compatibles; conservar la semántica de filtros dependientes del tiempo. No confundir cierre de sesión con fallo de FFmpeg. El anfitrión debe preservar datos privados y controlar reejecuciones; no iniciar un servicio ni publicar activos.

## Reversión y criterios
Revertir commits candidatos secuencialmente; no reusar checkpoints de código anterior si sus huellas difieren. Validar duración, fotogramas, audio, interrupción real, corrupción, reanudación y regresión Direct. El canal beta no constituye estabilidad ni certificación perceptual de canto.
