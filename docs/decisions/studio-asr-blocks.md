# ASR por bloques y pista de análisis vocal

Estado: candidato · 0.6.5-beta.1

El reloj de reconocimiento usa PCM mono 16 kHz, ventanas de 10–60 s con contexto de un segundo y asignación por centro de palabra al bloque propietario. La unión descarta conflictos temporales; no rellena omisiones. Cada JSON se vincula a PCM, audio maestro, lengua, código, inventario de pesos y ventana. El timeout conserva los bloques verificados y reintenta únicamente los restantes. El trabajador se inicia por bloque, con coste de carga del modelo; preferir 30 s y medir con pesos reales antes de ajustar. El maestro permanece intacto.

El realce nativo reduce bajas/altas frecuencias mediante pasa banda aproximado 100–3800 Hz sobre downmix mono. No es aislamiento neuronal ni garantiza separar voz e instrumentos. Es opcional, puede degradar voces fuera de fase o eliminar armónicos; comparar con audio sin filtro. No se incorporan dependencias ni modelos descargados. Métricas WER y error temporal comparan contra referencias suministradas, con cobertura explícita; no se certifica un corpus inexistente.
