# Alineación fonética local y recuperación

## Contexto y decisión

El karaoke necesita inicio y fin de palabra sobre el maestro real. Los servicios externos implican transferencia y posible costo; las marcas uniformes no son evidencia. Se elige CTC con modelo acústico español Wav2Vec2 y reglas G2P locales por su vocabulario IPA, peso acotado frente a variantes multilingües y disponibilidad de SafeTensors. No se entrena un modelo propio. La ficha upstream declara MIT y distribución de pesos independiente; registrar revisión y SHA-256. No se redistribuyen modelos ni se instalan dependencias sin revisión.

Separar lexicón, alineador DP, adaptador, orquestador y worker. Se reutiliza el journal de Studio para NPY segmentados con reloj absoluto. Después del render de inferencia, el editor conserva el texto y exige aprobación de cada frase. Score heurístico y cobertura rechazan evidencia insuficiente, pero no certifican precisión; pronunciaciones especiales requieren diccionario explícito. No mezclar caché con archivos públicos.

## Recursos y aceptación

CPU, bloques 20 s + contexto, máximo 600 s, 30 000 frames y 64 millones de celdas DP. Pruebas deterministas del algoritmo, entrada, ausencia de pesos, checkpoint, restauración y contrato de revisión. El preflight real mide decodificación y pronunciaciones; el modelo neuronal, el canto real y la exactitud perceptual deben comprobarse en entorno provisto. Reversión: revertir commit candidato; no cambia esquema EDL ni Direct.

## Fuentes

- https://huggingface.co/Cnam-LMSSC/wav2vec2-spanish-phonemizer (ficha, licencia declarada y dataset).
- https://huggingface.co/Cnam-LMSSC/wav2vec2-spanish-phonemizer/tree/6e8a11b261acab0fb6ab6258b7082a2e88b4ed36 (archivos/revisión).
- https://huggingface.co/Cnam-LMSSC/wav2vec2-spanish-phonemizer/blob/main/model.safetensors (SHA-256).
- https://pytorch.org/get-started/previous-versions/ (runtime CPU).
