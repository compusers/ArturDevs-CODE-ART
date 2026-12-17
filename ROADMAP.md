# Roadmap Motion Cinema

| Versión | Alcance | Estado |
|---|---|---|
| 0.9.0 | Compositor multicapa y efectos | Publicado, pruebas técnicas |
| 0.9.1 | Subtítulos dinámicos | Publicado, pruebas técnicas |
| 0.9.2 | Data Motion | Publicado, pruebas técnicas |
| 0.9.3 | Perspectiva 2.5D | Publicado, pruebas técnicas |
| 0.9.4 | Interface & Concept Motion | Publicado, pruebas técnicas |
| 0.9.5 | Seamless Loop, QA de exportación y comparación audiovisual | Implementado; producción promocional real completada en rc.1 |
| 1.0.0-rc.1 | Candidato, matriz y validador de promoción | Validación técnica aprobada; pendiente validación perceptual integral |
| 1.0.0-rc.2 | Configuración adaptativa, presets, estado/idempotencia, revisión unificada y schema 2 | Candidato; validar integración en chat independiente |
| 1.0.0 | Estable | Bloqueada hasta completar la matriz de aceptación |
| 1.1.0 | Perfiles persistentes multi-proyecto y reutilización controlada | Propuesto; después de estable |

## Puertas para estabilidad

- Suite acumulada, contratos de visual_gate, loop y QA de exportación, sin fallos.
- Full HD horizontal y vertical, H.264/AAC, 30 FPS, reloj exacto, misma mezcla PCM, decodificación íntegra, portadas y marca; prueba técnica reproducible.
- Una nueva producción informativa o promocional integral con arte neuronal original por plano y formato, personaje requerido, guion verificado, voz utilizable y sincronización real. Documentar aprobación/revisión según el flujo.
- Revisar tres ciclos consecutivos de cada formato final con audio y subtítulos: escena inicial/final, movimiento, estética, legibilidad, continuidad semántica y sonora, marca y CTA.
- Prueba independiente de activación desde un chat nuevo: prompt completo sin menú, prompt incompleto con un único menú, reanudación sin duplicar, respeto de selección y recuperación de MP4/portadas. Un fixture sintético nunca sustituye la producción integral.
- No etiquetar estable hasta obtener evidencia y aceptación; la plataforma social puede probarse con publicación autorizada, sin prometer reproducción sin pausa a terceros.

Ejecutar `python tools/release_gate.py`: código 1 mientras haya bloqueos y código 0 solo cuando todos los criterios requeridos estén documentados como aprobados. La promoción sigue requiriendo revisión de evidencia real y aceptación del mantenedor. No alterar estados sin pruebas.
