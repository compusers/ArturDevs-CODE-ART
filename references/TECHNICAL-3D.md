# CODE ART STUDIO 3D
Desde la raíz, ejecutar `python -m studio render-3d examples/three/model.json --output output/model`. Blender 4.3 local.

## Activación
«Utilizando CODE ART STUDIO 3D» selecciona la rama candidata studio/pilot. Con «plano arquitectónico» usar architecture. La frase guía al asistente con acceso a esta rama. No instala herramientas. Los modelos de escena son independientes de la EDL. Entregar el MP4 como fuente al montaje Studio, conservar la política de licencias y voz del proyecto.

## Ejecución local
Requiere Python 3.11+, Pillow, DejaVu Sans Bold, Blender 4.3 con Cycles, ffmpeg y ffprobe en PATH. Sin red ni modelos externos. Ejemplos reproducibles en examples/three.

```bash
python -m studio render-3d examples/three/home.json --output output/home --start 0 --end 30
python -m studio render-3d examples/three/home.json --output output/home
python -m studio lab-3d examples/three/home.json --output output/lab.html
node tests/three_lab_smoke.mjs output/lab.html
python -m unittest discover -s tests -p test_three.py
```

Carpeta privada independiente por trabajo. Una escritura simultánea por carpeta. Rango desde cero, fin excluido, --chunk de 1 a 120, --frames-only para omitir MP4. Para distribuir, ejecutar rangos en carpetas independientes con idéntico job.json, copiar únicamente conjuntos completos PNG/JSON/OK por índice a la primera y ejecutar allí el intervalo completo. Conservar solo cachés propias. Se revisan huellas y dimensiones antes de reutilizar. Si Blender se interrumpe, se repite el bloque sin certificar. Un cambio de motor o entrada requiere una carpeta nueva. MP4 sin audio a 30 fps.

## Contrato
- frames de 1 a 18000. format horizontal, vertical o square. quality draft, hd o full (360, 720 o 1080 en el lado corto). camera orbit, front, plan, detail, follow (péndulo) o reveal (arquitectura). mark es el identificador de una pieza y label su rótulo opcional.
- model admite radius de 0.30 a 1, explode y cutaway (oculta la pieza central). crank muestra una biela rígida con émbolo. flow representa un circuito ilustrativo, medium eléctrico, hidráulico o datos.
- balance usa péndulo invertido de 1 m con pivote fijo y control proporcional derivativo. angle inicial en grados, gain y damping en unidades normalizadas, tope de 65°. telemetry.json contiene muestras simuladas, no datos medidos.
- architecture utiliza width y depth en metros, height de 2 a 6 (2.7 por defecto, explicitar cuando sea ilustrativa), rooms como [nombre,x,y,ancho,fondo], walls como [x1,y1,x2,y2]. Origen inferior izquierdo. El área suma rectángulos sin descontar muros. Huecos por discontinuidades. No importar documentos como ejecutables. Para PDF, verificar cotas y transcribir o preparar geometría específica por planta. Sin lectura CAD automática.
- El visor HTML aproxima las caras por profundidad media y muestrea la animación de forma acotada. Se pueden producir oclusiones distintas a Blender. El selector permite identificar una pieza o habitación. Sin conexión ni dependencias web.
