"""Static accessible status snapshot; refresh by re-exporting the current journal."""
import html
from pathlib import Path

def write_snapshot(state,output):
    output=Path(output)
    if output.exists():raise ValueError("monitor destination exists")
    def clean(value):return html.escape(str(value if value is not None else "—"))
    journal=state.get("checkpoint",{})
    body="".join(f"<div><dt>{clean(label)}</dt><dd>{clean(value)}</dd></div>" for label,value in (
        ("Estado",state.get("state")),("Versión",state.get("version")),("Checkpoint",journal.get("state")),
        ("Artefacto actual",journal.get("active")),("Artefactos registrados",journal.get("artifacts",0)),
        ("Artefactos presentes",journal.get("valid",0)),("Artefactos esperados",journal.get("expected_artifacts")),("Formatos disponibles",", ".join(journal.get("verified_formats",[]))),("Formatos pendientes",", ".join(journal.get("pending_formats",[]))),("Segmentos por formato",journal.get("timeline_segments",0)),
        ("Verificación de bytes",journal.get("byte_verification",False)),("Error",state.get("error") or journal.get("error"))))
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(f'''<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>CODE ART STUDIO · Estado</title><style>body{{font:16px system-ui;background:#16191f;color:#f3f4f6;margin:0}}main{{max-width:900px;margin:auto;padding:clamp(18px,5vw,48px)}}h1{{font-size:clamp(1.5rem,4vw,2.5rem)}}p{{color:#c4cad3}}dl{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px}}dl div{{padding:16px;border:1px solid #46505d;border-radius:10px;background:#202731}}dt{{color:#c4cad3;font-size:.85rem}}dd{{margin:8px 0 0;font-weight:650;overflow-wrap:anywhere}}strong{{color:#f1ca82}}</style><main><h1>CODE ART <strong>STUDIO</strong></h1><p>Estado de producción · instantánea local. Exporta un nuevo estado para actualizar. Los archivos presentes no equivalen a decodificación completa.</p><dl>{body}</dl></main></html>''',encoding="utf-8")
