# ADR — continuidad de producción Studio

## Contexto y objetivo
El render de una canción completa requiere varias operaciones costosas. La persistencia local de 0.5 permite reutilizar artefactos intactos, pero no garantiza actividad durante FFmpeg ni recuperación cuando el anfitrión pierde su espacio.

## Decisión
Mantener Python/FFmpeg, EDL schema 1 y rama candidata; evitar servicios remotos y dependencias nuevas. Incorporar actividad estructurada con timeout por comando, pausa por presupuesto entre artefactos y reintentos limitados a timeout. Dividir la normalización únicamente para cortes compatibles; conservar la semántica de filtros dependientes del tiempo. No confundir cierre de sesión con fallo de FFmpeg. El anfitrión debe preservar datos privados y controlar reejecuciones; no iniciar un servicio ni publicar activos.

## Reversión y criterios
Revertir commits candidatos secuencialmente; no reusar checkpoints de código anterior si sus huellas difieren. Validar duración, fotogramas, audio, interrupción real, corrupción, reanudación y regresión Direct. El canal beta no constituye estabilidad ni certificación perceptual de canto.

## Reloj y caché
La nueva pista invalida las marcas observadas anteriores. La propuesta de retiming cuantiza por acumulación y bloquea render hasta revisión; no sustituye una edición semántica ni sincronía de actuaciones. El índice de dependencias privado conserva solo referencias a bytes verificados de una revisión del mismo motor; una modificación de audio sin cambios visuales no debe recodificar video. El montaje que altera duraciones puede obligar a regenerar visuales. El índice se considera una optimización, no una fuente de autoridad.

## Portabilidad
El gestor usa una carpeta privada por proyecto y un ZIP sin compresión con índice SHA-256. El modo reducido depende de fuentes originales exactas; la restauración valida el inventario y no ejecuta contenido. Para evitar duplicar gigabytes no se archivan entregas publicadas ni índices auxiliares; los MP4 finales validados se conservan como checkpoints y permiten publicar de nuevo. La entrega parcial verifica bytes/decodificación. El almacenamiento durable lo controla el anfitrión con su conector autorizado; no existe integración nativa con la interfaz de ChatGPT ni persistencia si no se guarda el ZIP.
