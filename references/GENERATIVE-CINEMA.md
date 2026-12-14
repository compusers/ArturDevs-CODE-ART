# Dirección artística — Editorial Cinema

## Principio
La imagen cuenta una parte concreta de la historia. Crear una familia visual original para cada encargo. No anclar la producción a escenarios o diseños históricos, no introducir presentadores en todos los planos ni repetir una misma imagen con movimientos artificiales. Las ilustraciones explicativas pueden contener elementos informativos integrados, con una jerarquía clara y suficiente contraste. El estilo se adapta al tema y no al personaje. Cada videoclip informativo, educativo o promocional debe contener al menos un personaje original generado para la producción, visible en las ilustraciones de cada formato. Seleccionar su función narrativa, aspecto y expresiones según el guion, salvo identidad expresamente solicitada. No es necesario que aparezca en todas las escenas.

## Recursos de lenguaje audiovisual
- Escena narrativa: representar una situación y su entorno, con objetos significativos y profundidad.
- Explicación visual: corte de una estructura, comparación antes/después, escala o representación de un mecanismo, con elementos y rótulos precisos.
- Ilustración de concepto: metáfora visual, detalles y símbolos integrados en una composición expresiva.
- Personaje: expresiones y poses completas generadas en contexto; alternar primeros planos, planos medios y escenas sin personaje.
- Texto: títulos breves y énfasis sincronizado; rótulos, subtítulos y CTA legibles. No hacer del texto flotante o de los iconos genéricos toda la escena.

La referencia educativa sobre memoria humana aporta un principio útil: convertir ideas abstractas en objetos y diagramas comprensibles, integrados con un personaje expresivo y una composición de alto impacto. No prescribe su paleta, fondo, protagonista ni diseño para otros temas. Las muestras externas ofrecen variedad de técnicas —ilustración narrativa, cómic, composición tridimensional estilizada, cortes explicativos y comparaciones—, no una plantilla a copiar.

## Receta
1. Desglosar la narración en unidades de significado. Proponer planos nuevos que representen la acción o el concepto; evitar que todas las frases se ilustren con la misma pose del presentador. Adaptar cantidad y duración de planos al contenido y al audio, no imponer un número fijo.
2. Establecer continuidad específica de la producción: estilo, paleta, personajes, diseño de objetos y ambientes cuando proceda. Diseñar al menos un personaje coherente entre formatos y planos; si se pide Ahtziri, incluirla y leer obligatoriamente characters/ahtziri.json antes de generar sus imágenes. Regenerar sus poses completas y adaptar vestuario, ambiente y estilo al encargo. No reutilizar escenarios, renders, fichas gráficas o poses históricas. Una nueva referencia facial del usuario es válida para el encargo si se solicita expresamente.
3. Generar las ilustraciones individuales mediante el proveedor neuronal realmente disponible, en 16:9 y 9:16 independientes. Preferir resolución suficiente para el encuadre final. Componer de forma intencional zonas seguras y textos informativos. Revisar exactitud del contenido, ortografía, identidad y anatomía. Verificar visualmente que las imágenes de cada formato incluyen al personaje previsto; no basta con mencionarlo en el guion o en el manifiesto.
4. Presentar las imágenes reales de ambos formatos para aprobación agrupada con guion y narración. Conservar cada original; un contacto es una herramienta de revisión, no un máster. No avanzar al render sin aprobación visual.
5. Componer con cámara, objetos, diagramas, luz, partículas, texto, transiciones y, si hay capas coherentes, parallax. Usar poses completas nuevas cuando cambie la acción; no usar articulaciones, recortes del personaje o deformaciones de su cuerpo. No confundir fundidos o interpolaciones con animación corporal continua. Dar prioridad al significado de cada plano y a la cadencia del audio.

## Contrato de activos
Crear un manifiesto JSON con schema=1, style=generative-cinema (identificador técnico conservado por compatibilidad), approval=pending o approved, y scenes (id, duration en segundos, assets.horizontal y assets.vertical). Cada recurso declara path relativo, sha256, origin=generated-image y approved booleano. Registrar también la intención informativa del plano, el prompt, los personajes visibles y el identificador no secreto de la generación cuando se disponga. Registrar la ficha JSON utilizada cuando se solicite Ahtziri. Estos datos complementan la revisión perceptual; el validador estructural existente no detecta personajes. Conservar los activos de esta producción por separado de la metodología pública. Cambiar approval solo con evidencia de aprobación del usuario.

Ejecutar `python tools/visual_gate.py manifest.json --assets assets` con Python 3.10+ y Pillow. El validador comprueba estructura, archivos, aspecto, hashes y aprobación declarada; no reconoce caras, calidad artística, procedencia neuronal, ni verifica por sí mismo la decisión humana. Si no está disponible, aplicar comprobaciones equivalentes. No declarar aprobado ni generado un activo sin evidencia.

## Salida
Dos composiciones independientes, una narración maestra, MP4 H.264/AAC. Mantener duración y reloj comunes. La producción de imágenes y la ejecución del render dependen de las herramientas disponibles.
