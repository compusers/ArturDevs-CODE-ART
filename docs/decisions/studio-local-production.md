# Producción local avanzada y frontera de escritorio

Estado: candidato · 0.9.0-rc.1

La mezcla multitrack usa hasta 12 pistas explícitas voice/music/sfx, reloj a 48 kHz, ganancias, fades, reducción opcional de música por voz, limitador y salida AAC compartida por formatos. El modo master previo no se altera; no se usa mezcla para simular sincronización musical. La máscara rectangular manual con dos posiciones usa interpolación en el reloj de clip y conservación de fase; no promete detección/tracking de objetos ni anonimización certificada.

La cola local procesa como máximo 25 proyectos ya inicializados, secuencialmente, con bitácora atómica, lease local, presupuesto cooperativo en checkpoints y revalidación de entregas al reanudar. No ejecuta scripts arbitrarios ni modifica originales. No se usa paralelismo hasta medir memoria, rendimiento y estabilidad. La EDL rechaza eventos temporales al reclock musical hasta que se reautoricen sus relojes; no conserva marcas silenciosamente.

El candidato local se ejecuta vía CLI Python/FFmpeg y exporta HTML5. El editor Windows se mantiene fuera de esta release: futura aplicación separada, reutilizando el contrato de timeline, capa de audio, filtros, transiciones, keyframes, checkpoints y verificador. Se recomienda revisar licencia y distribución de FFmpeg, dependencias, GPU, instalador y aislamiento del proceso antes de seleccionar UI. No se incorpora un ejecutable Windows sin probarlo en Windows.
