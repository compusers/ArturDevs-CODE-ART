# Selección de personajes — Editorial Cinema

## Prioridad de selección

Resolver el reparto antes de generar imágenes y registrar las fichas consultadas. Mantener al menos un personaje original generado en cada formato de toda producción promocional, informativa o educativa. No es obligatorio que aparezca en cada plano.

1. **Identidad explícita:** si el usuario solicita Ahtziri, leer `characters/ahtziri.json` e incluirla; si solicita Arturo, leer `characters/arturo.json` e incluirlo. Si solicita ambos, incluir ambos. No sustituir un personaje nombrado por otro.
2. **Personaje masculino o femenino sin nombre:** utilizar Arturo como referencia preferente del personaje masculino y Ahtziri del femenino. Si se solicitan ambos géneros, utilizar ambos perfiles. La selección se aplica cuando son compatibles con las características expresas del papel; no cambiar edad, identidad, época, profesión u otros requisitos narrativos impuestos para forzar su aparición. Si se solicita otro personaje concreto o uno con características incompatibles, generar el personaje adecuado.
3. **Personas, grupos o reparto plural sin nombres:** generar personas diferentes, con identidades visuales, edades adultas o infantiles cuando corresponda al guion, expresiones y roles variados. Incluir a Ahtziri y Arturo en la medida de lo posible si el número de personas y el contexto lo permiten. No duplicar sus rostros en personajes secundarios ni aumentar arbitrariamente el número solicitado. No inventar identidades de personas reales.
4. **Sin indicación de identidad, género o grupo:** crear al menos un personaje apropiado al contenido. Puede elegirse un perfil registrado cuando aporte valor, sin imponerlo automáticamente. Las peticiones explícitas de un personaje distinto prevalecen.

Los perfiles describen facciones observadas y rasgos de continuidad, no un cuerpo, una pose fija o una fotografía. No garantizan reproducción facial exacta. Separar identidad y estilo; aplicar las restricciones identity_constraints si existen y revisar contornos, facciones y continuidad visual sin tratar la estilización como permiso para sustituir el rostro. Generar nuevamente ilustraciones completas para cada plano y formato, con vestuario, expresiones, poses, iluminación y escenario adaptados al guion. No reutilizar activos históricos ni rigs. No atribuir a Arturo una voz específica: su ficha no tiene una voz aprobada. Para Ahtziri conservar Ingrid como preferencia cuando corresponda. No inferir características personales ajenas al diseño visual.

## Control antes del render

Registrar en el manifiesto cada personaje (id, nombre, identity_source y profile_path cuando se use un JSON), y los identificadores de personajes visibles en cada recurso. Verificar visualmente que los personajes nombrados o seleccionados aparecen en ambos formatos y que sus facciones son coherentes. En grupos, verificar variedad y respetar el número y el contexto. Corregir imágenes que no cumplan antes de solicitar aprobación en el flujo ordinario o de renderizar en producción directa. El validador de archivos no reconoce rostros ni determina por sí mismo el reparto. Los datos declarados no sustituyen la revisión visual.

No publicar fotografías personales, referencias originales, datos biométricos calculados, ni imágenes generadas de la producción en el repositorio de la metodología. Las fichas textuales forman parte del diseño de personajes y se usan solo cuando corresponden al encargo.
