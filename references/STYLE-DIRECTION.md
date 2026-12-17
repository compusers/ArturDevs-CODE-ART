# Dirección de estilo y diseño

## Resolución del estilo
Leer `styles/catalog.json` antes de elaborar los prompts de generación. Una indicación explícita del usuario sobre estilo visual prevalece sobre el estilo contextual. Interpretar sinónimos y expresiones en español. Seleccionar la estética por contenido cuando no se especifique: ilustración editorial colorida para explicaciones visuales cuando resulte adecuada, fotografía para encargos que la requieran, y otras opciones según guion y público. No asumir fotorrealismo por defecto.

| Solicitud | Resultado visual esperado |
| --- | --- |
| Caricatura | Ilustración realmente colorida, expresiva y estilizada, líneas y formas claras, personajes y escenarios ilustrados. No fotografía. |
| Real o realista | Apariencia fotográfica verosímil, anatomía y texturas naturales, iluminación plausible. |
| Cinematográfico | Encuadres narrativos, luz motivada, profundidad, gradación y continuidad. Puede combinarse con ilustración o realismo. |
| Vintage o retro | Paleta, textura, tipografía y utilería acordes a la época definida, sin sacrificar legibilidad. |
| Editorial | Ilustraciones informativas, objetos, metáforas, diagramas y jerarquía visual. |
| Cómic | Lenguaje gráfico de historieta, contornos expresivos y acción clara. |
| 3D estilizado | Volumen aparente, materiales estilizados y profundidad; no implica disponer de modelos 3D reales. |
| Acuarela | Textura pictórica, lavados de color y formas expresivas legibles. |

El catálogo es extensible. Para otros estilos pedidos, describir sus rasgos y registrar una dirección artística propia; no sustituir el estilo solicitado silenciosamente. Las combinaciones explícitas son válidas: por ejemplo, caricatura cinematográfica conserva la ilustración colorida y añade dirección de cámara y luz de cine; vintage realista mantiene el medio fotográfico con tratamiento de época. No mezclar medios o estéticas por accidente entre escenas o formatos.

## Brief visual antes de generar
Definir un brief único para la producción: estilo solicitado, preset base, tratamientos adicionales, paleta, tipo de representación, iluminación, diseño de personajes, escenarios, composición, tipografía, detalles que deben evitarse y continuidad. Aplicarlo a cada prompt de generación de imágenes. Identidad y estilo son dimensiones distintas: leer las fichas de personajes seleccionados y conservar sus rasgos distintivos aunque cambie el estilo, la pose, el vestuario o el encuadre. No convertir facciones de Ahtziri o Arturo en un rostro genérico; evitar cambios de geometría facial entre formatos. La estilización solicitada permite simplificar, no reemplazar, la identidad.

## Revisión y aprobación
- Confirmar que cada imagen materializa el estilo solicitado, no solamente que el prompt lo menciona.
- Revisar continuidad de paleta, iluminación, diseño, proporciones y personajes entre planos y formatos.
- Reservar áreas seguras, jerarquía informativa y contraste para subtítulos y CTA. No depender de texto extenso incrustado en el arte.
- Presentar las imágenes de los formatos solicitados en la aprobación agrupada del flujo ordinario; con producción directa configurada o por audio inicial, revisar internamente y continuar sin pausa. Si existe incoherencia de estilo o facciones, corregir las escenas afectadas antes del render.
- Registrar `art_direction` en el manifiesto (estilo solicitado o contextual, preset base, tratamientos, brief y controles visuales). Mantener `style=generative-cinema` como identificador técnico del esquema existente, no como nombre estético.
- El validador estructural no reconoce estilos ni facciones: verificar visualmente y no afirmar una aprobación inexistente.

No se modifican las reglas de generación de escenas originales, reparto, prohibición de rigs, narración compartida, revisión visual ni exportación dual. El catálogo no instala generadores ni certifica resultados.

## Identidad gráfica y apertura
Aplicar references/BRANDING-TEASER.md al brief visual de cada formato, reservar espacio para la marca de agua adaptativa y diseñar portadas teaser legibles si se habilitan. Si se solicita sin marca, mantener portadas y apertura sin el isotipo CODE ART.
