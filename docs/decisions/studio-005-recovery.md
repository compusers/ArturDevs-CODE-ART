# ADR — Studio 0.5, recuperación persistente y letra alineada

## Contexto
El render temporario de Studio 0.4 pierde segmentos no publicados ante una interrupción; el ensamblaje previo podía volver a codificar toda una producción. El SVG de marca contiene márgenes transparentes que reducían el ancho efectivo. Los proyectos musicales requieren desactivación explícita de la letra y marcas verificables en el reloj del audio.

## Decisión
Conservar la arquitectura Python/FFmpeg y schema 1. Separar persistencia por huella y candado, composición por cuerpos/transiciones, alineación a observaciones de audio, marca basada en alfa y configuración HTML independiente. Mantener un audio común y publicar todas las salidas tras QA. Usar un modelo ASR local opcional exclusivamente si está instalado y se proporcionan pesos locales; el camino obligatorio es importar marcas observadas. El algoritmo de coincidencia monotónica no interpola palabras.

## Alternativas
Un solo MP4 provisional simplifica I/O pero fuerza rehacer ensamble ante error. Una cola remota agrega infraestructura y exposición de medios. Dividir por cuerpos y transiciones permite retomar y preservar los relojes sin servicios remotos. Cache completo por huella evita reutilizar contenido obsoleto al cambiar la EDL, aunque invalida conservadoramente otros artefactos compatibles.

## Consecuencias y límites
Se incrementa uso de disco por normalizados, segmentos y entregables. Los checkpoints requieren almacenamiento durable, y la reanudación ocurre al repetir el comando; el host puede automatizarlo sin duplicar menús. No se garantiza recuperación si se pierde el directorio. La normalización inicial se conserva por toma y los cuerpos de composición final se subdividen por duración. ASR de canto, sincronía perceptual sobre canciones reales y navegador siguen pendientes de piloto. El renderizador no modifica el cliente ChatGPT ni sube recursos privados.

## Criterios
Interrupción de proceso seguida de ejecución con checkpoints reaprovechados; detección de corrupción; validación por fotogramas, relojes, resolución y PCM; karaoke con marcas verificadas en ambos formatos, off sin sidecar; marca visible configurable; regresión Direct/Studio; documentación y estados pendientes explícitos. Publicación en studio/pilot, no promoción a main.

## Reversión
Revertir el commit candidato conservando historial. Los proyectos schema 1 previos siguen siendo válidos; las opciones nuevas requieren 0.5. Los directorios de checkpoints no se versionan y no se deben reutilizar con una revisión anterior.
