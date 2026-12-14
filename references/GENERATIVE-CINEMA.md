# Dirección artística — Generative Cinema

## Estética de referencia
Dos familias visuales sirven como guía, no como plantillas rígidas:
- Educación: personaje ilustrado expresivo en entorno narrativo con iluminación azul/violeta, diagramas luminosos, objetos reconocibles, jerarquía tipográfica y énfasis por color. Ejemplo: memoria humana, atención, codificación, hipocampo, memoria de trabajo, consolidación y recuperación. Verificar la exactitud conceptual.
- Publicidad con Ahtziri: caricatura semirrealista limpia, cabello castaño ondulado, blusa institucional blanca, pantalón negro, accesorios dorados; campus luminoso y aula detallada, sombras de contacto y perspectiva natural. Respetar el arte de identidad autorizado en lugar de reemplazarlo por una descripción cuando esté disponible. Si el personaje debe hablar, representar poses y expresiones coherentes; no simular sincronización labial sin evidencia.
En ambos casos, la ilustración es el contenido principal, no una decoración de un fondo de iconos.

## Receta de generación
1. Desglosar el guion en planos con propósito. Como punto de partida, 6–10 planos para 30–45 s, adaptados al audio. Seleccionar pose, cámara, acción, ambiente, expresión y foco.
2. Construir una ficha de continuidad de personajes, vestuario, paleta, locación y perspectiva. Adjuntar referencias aprobadas al generador si la herramienta lo permite; no inventar un archivo o referencia inaccesible.
3. Para cada plano generar una ilustración horizontal y una vertical, con dirección de cámara y distribución propias. Para una acción continua generar poses completas adicionales con referencias compartidas, no cortar o deformar miembros. Mantener encuadres legibles y zonas seguras para subtítulos/CTA; evitar marcas, texto inventado o elementos no solicitados.
4. Generar imágenes completas y limpias, preferentemente sin subtítulos incorporados. Si el arte requiere un rótulo, verificar ortografía e identidad. Usar un contacto solo para revisión, conservar cada imagen separada a resolución suficiente. No estirar imágenes ni recortar un formato para fabricar el otro.
5. Mostrar las imágenes de ambos formatos y el guion al usuario junto con el audio o su enlace real. Solicitar aprobación agrupada. El audio adjunto no permite omitir esta aprobación. Guardar nombres, secuencia, hashes y estado. Si falta el generador, informar el bloqueo y conservar el guion; no sustituir silenciosamente por motion graphics.
6. Tras la aprobación, componer los recursos mediante movimientos de cámara y efectos suaves, parallax solo con capas coherentes, transiciones y elementos animados útiles. Mantener fidelidad a las poses aprobadas. Animar diagramas u objetos con código si complementan la narración. No utilizar rig esquelético de personaje salvo instrucción explícita. No llamar animación de personaje a un fundido entre poses. Revisar fotogramas intermedios y eliminar interpolaciones que deformen caras o manos.

## Contrato de activos
Crear un manifiesto JSON con schema=1, style=generative-cinema, approval=pending o approved, scenes (id, duration en segundos, assets.horizontal y assets.vertical). Cada recurso tiene path relativo a la carpeta de activos, sha256 calculado del archivo, origin=generated-image y approved booleano. Conservar también prompt, proveedor/identificador no secreto, identidad y notas de composición si están disponibles. Cambiar approval solo tras una aprobación real del usuario; actualizar hashes y pedir nueva aprobación si se altera una imagen.

Ejecutar `python tools/visual_gate.py manifest.json --assets assets` con Python 3.10+ y Pillow. El validador comprueba archivos, tamaño, aspecto, aprobación declarada e integridad. No puede verificar si una imagen fue generada por IA, si la persona aprobó realmente el arte, ni si la imagen es atractiva. Esas comprobaciones son responsabilidad del director y del usuario. Las declaraciones falsas no son válidas.

## Salida
Dos composiciones independientes, una pista de audio maestra, MP4 H.264/AAC. Mantener sincronía con la narración original. El renderizador puede ser local o adaptado a las herramientas del anfitrión. Las imágenes no son el entregable final: la aprobación precede al render. Los activos de referencia privados no forman parte de la publicación pública.
