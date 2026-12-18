# Alineación híbrida local y transcripción interactiva

Estado: candidato · Studio 0.6.4-beta.1

El motor combina un guion canónico con observaciones de ASR importadas o generadas localmente y, si está disponible, candidatos CTC. Se aceptan coincidencias léxicas que aparecen inequívocamente en toda subsecuencia común máxima; se conservan los límites observados. La discrepancia temporal mayor a 150 ms invalida la candidatura conjunta. Los eventos espectrales cercanos son información auxiliar, nunca límites de palabra. Todas las frases requieren revisión antes del karaoke. La tolerancia es una heurística, no una métrica de exactitud.

El backend ASR exige un modelo CTranslate2 local con inventario completo y manifiesto SHA-256 externo de procedencia confiable. No instala ni descarga dependencias. Los artefactos completos se guardan de manera atómica con claves de audio, pesos, runtime, idioma y código; una ejecución interrumpida antes de completar el ASR debe repetir esa inferencia. Los bloques CTC y los artefactos ya validados se conservan.

Academy exporta las marcas validadas al reproductor HTML5 sin modificar el reloj del video. El modo predeterminado conserva los subtítulos incrustados; el modo player deja el video libre de sobreimpresión, con pistas opcionales WebVTT y transcripción buscable. Los saltos usan el mismo gate que los capítulos. El resaltado por palabra requiere fin e inicio explícitos. El MP4 sigue siendo lineal; el comportamiento interactivo pertenece al reproductor adjunto.

Se mantienen pendientes la inferencia real con pesos verificados, la revisión auditiva, la prueba de navegador real y el piloto pedagógico. No se promueve main.
