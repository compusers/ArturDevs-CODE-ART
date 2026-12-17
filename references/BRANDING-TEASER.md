# Identidad visual y portadas teaser

## Activos oficiales
- SVG maestro: `assets/branding/ArturDevs-CodeArt-Blanco-Plata.svg`.
- JSON vectorial equivalente: `assets/branding/ArturDevs-CodeArt-Blanco-Plata.json`.
- Isotipo blanco y plata, fondo transparente, viewBox 0 0 750 750. No redibujarlo con IA ni sustituirlo por texto o marcas aproximadas. El SVG es la fuente de render; el JSON describe geometría, capas y degradados, no es Lottie.
- Excepción explícita a la prohibición de activos históricos: este recurso de identidad corporativa se reutiliza por diseño, no como fondo, personaje o escena. Los activos originales se conservan intactos; rasterizar con transparencia cuando el compositor lo necesite. No cargar dependencias externas del SVG.

## Marca de agua adaptativa
Activada por defecto en todos los videoclips, ambos formatos y portadas. Si se pide «sin marca de agua», «sin watermark» o equivalente, desactivarla para esa producción, sin añadirla al arte generado, apertura, cierre o fotogramas intermedios. No eliminar marcas de terceros, marcas del cliente o créditos obligatorios. No pedir autorización adicional para esta preferencia.

Componer el isotipo como capa independiente en posproducción, nunca pedir al generador neuronal que lo dibuje. Mantener relación de aspecto, degradados y colores oficiales. Recortar solo el margen transparente al calcular su tamaño visual; no cortar geometría. Elegir posición por plano y formato según caras, texto, subtítulos, CTA, gráficos, marca del cliente y zonas de interfaz del canal. Como punto de partida, usar un ancho visual de 9–14 % del lado corto, opacidad 0.65–0.9 y margen de 4–6 % del lado corto; adaptar según legibilidad y composición. Estos rangos son orientativos, no límites rígidos. En vertical reservar además las zonas de interacción derecha y parte inferior, y verificar el encuadre real del canal objetivo. No garantizar que una zona sea segura en todas las aplicaciones.

Preferir una posición estable dentro de cada plano. Si un rostro, objeto, texto o transición invade su área, ajustar ubicación o escala en el corte o mediante transición breve y suave; se permite variación por fotograma cuando sea necesaria. Evitar saltos continuos, parpadeos, movimiento distractor y superposición de información. Para fondos claros usar contraste local discreto (sombra neutra o respaldo translúcido) sin alterar el logo. No usar una placa opaca grande ni deformar el isotipo.

## Portadas teaser y arranque
Por defecto generar portadas. Con covers=false según PRODUCTION-CONFIG.md, omitir portadas separadas y teaser asociado, mantener una apertura visible desde t=0. La marca conserva su configuración independiente.
Generar una imagen horizontal 16:9 y otra vertical 9:16, de composición independiente, con el estilo, personaje cuando corresponda, tema, gancho visual o texto breve y branding autorizado. Si se solicita solo un formato, entregar solo su portada correspondiente. Título legible incluso como miniatura, sin sobrecarga, evitando fondos vacíos o totalmente negros. Un teaser debe representar el contenido real, sin promesas engañosas.

Entregar las portadas como PNG o JPG separados, preferentemente a la resolución final del MP4. Iniciar cada video en t=0 con la portada o una variante animada reconocible, con apertura orientativa de 0.8–2 s. Integrar el gancho dentro del reloj maestro y de la duración de narración; no añadir silencio, retrasar subtítulos, truncar audio ni desincronizar para acomodarlo. No empezar con negro, un fundido desde negro ni un fotograma transparente; evitar también tramos negros innecesarios. Un cierre breve con contenido visible es preferible a dejar negro prolongado. No confiar únicamente en metadatos de carátula MP4: las galerías pueden elegir fotogramas diferentes y la miniatura definitiva depende de la aplicación. No garantizar su selección exacta.

## Revisión y entrega
En el flujo ordinario presentar portadas junto con las escenas para aprobación. Con producción directa, generar si están habilitadas y revisar internamente portadas y marca sin pausa adicional. Verificar dimensiones, legibilidad a tamaño miniatura, fotograma inicial decodificado y muestras de cada plano y transición, incluyendo zonas seguras y contraste. Si se solicita sin marca, inspeccionar inicio, escenas, cierre y portadas para comprobar su ausencia. Verificar audio y duración común. Entregar MP4 de formatos solicitados y portadas reales cuando se habiliten, con enlaces funcionales.

Registrar en el manifiesto `branding.watermark_enabled`, `branding.asset_id` (nulo si se desactiva), estrategia/posiciones por formato y `covers` con rutas, hashes y gancho por formato. Registrar resultado de inspección de portada y primer fotograma, no aprobar archivos inexistentes. El validador visual histórico verifica escenas, no presencia de logotipo ni contenido de las portadas. Estas comprobaciones deben realizarse sobre los archivos finales. No afirmar que un compositor existente incorpora automáticamente estas reglas si no se ha probado.

## Cierre circular
Cuando se seleccione Seamless Loop, diseñar la portada/gancho y el último plano como una pareja visual. Mantener presencia (u omisión) del isotipo coherente en la unión, sin cubrir subtítulos ni CTA. Aplicar [SEAMLESS-LOOP.md](SEAMLESS-LOOP.md); no añadir fotogramas a la duración.
