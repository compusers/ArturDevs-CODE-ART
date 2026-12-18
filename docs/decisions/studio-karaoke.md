# Alineación revisable por palabra

## Decisión

Mantener el esquema EDL 1 y extender el cue de palabra con fin opcional. La duración procede de marcas observadas mediante transcripción importada o edición escuchada; el motor no calcula tiempos por reparto uniforme. La revisión de cada frase y el hash del maestro previenen exportaciones completas no verificadas. Preservar el flujo EDL previo, separación Direct/Studio y caché por dependencias.

## Límites

La importación no invoca proveedores. El ASR local opcional requiere instalación y pesos explícitos; reconocimiento de canto, sincronía editorial y navegador se validan por separado. Los borradores contienen datos privados y se conservan fuera de Git. La prueba rasterizada sintética demuestra el barrido y la pausa, no la exactitud cantada.

## Reversión

Revertir el commit candidato sin reescribir historial. Los cues anteriores con solo inicio conservan compatibilidad.
