# Exportación Academy LMS sin servicios externos

Estado: candidato · 0.8.0-beta.1

Se genera un ZIP de candidato SCORM 1.2 con imsmanifest.xml, SCO HTML5, scripts locales, pista de subtítulos y un MP4 validado contra su informe y decodificado nuevamente. El empaquetador reconstruye la lección desde datos validados y código propio; no incluye archivos adicionales ni JavaScript alterado en la carpeta de salida. El adaptador busca API en ancestros/opener de forma acotada, inicializa, recupera suspend_data, confirma posición y estado de finalización, y termina la sesión al salir. Si detecta un LMS no usa el almacenamiento local de otro alumno. No informa calificaciones por ejercicios de reintento ilimitado. Sin API se mantiene el modo local.

La exportación de progreso JSON puede convertirse a una declaración xAPI offline con actor y actividad expresamente suministrados. No se contacta un LRS, se evita atribuir identidad no aportada y la declaración se genera con ID determinista. El registro afirma experiencia/finalización de la sesión, no grado académico.

Referencias: SCORM 1.2 Run-Time Environment (https://xml.coverpages.org/SCORM-12-RunTimeEnv.pdf), ADL xAPI Data (https://github.com/adlnet/xAPI-Spec/blob/master/xAPI-Data.md). Las comprobaciones XML, ZIP y API simulada no certifican conformidad ni importación en un LMS real; esa aceptación permanece pendiente.
