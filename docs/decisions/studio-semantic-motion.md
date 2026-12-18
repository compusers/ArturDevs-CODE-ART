# Línea temporal semántica y capas animadas

Estado: candidato · 0.6.6-beta.1

La EDL incorpora scene_events con inicio explícito o referencia por índice a una palabra que tenga inicio/fin validados. El reloj permanece a 30 FPS; el inicio se redondea hacia el siguiente fotograma. No se deriva un tiempo de una transcripción no revisada ni se agrega un evento ambiguo. Los títulos y llamadas usan fade, slide o pop; los contadores muestran el objetivo numérico proporcionado y se actualizan a cinco pasos por segundo. Las ubicaciones top/center no compiten entre sí en el mismo intervalo; no se ofrece maquetación libre ni tracking neuronal.

Las capas PNG de cada clip pueden moverse de posición normalizada inicial a final con interpolación lineal o suave; movimiento independiente por capa permite un efecto de profundidad sencillo. Las transiciones y cortes conservan los PTS del montaje global para el ASS de los eventos; captions y watermark siguen siendo independientes. La normalización con capas animadas mantiene el clip completo por su dependencia temporal. Los resultados se verifican por frames y decodificación; no se certifica todavía edición multipista arbitraria ni composición 3D.
