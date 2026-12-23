"""Studio CLI. No network or paid providers."""
import argparse
import json
import signal
from pathlib import Path
from studio.contract import load, resolve, VERSION
from studio.media import preflight
from studio.render import render,BRAND

def main():
    def terminate(_signum,_frame):
        raise KeyboardInterrupt("render interrupted")
    signal.signal(signal.SIGTERM,terminate)
    p=argparse.ArgumentParser(description="CODE ART STUDIO "+VERSION)
    p.add_argument("--version",action="version",version=VERSION)
    sub=p.add_subparsers(dest="command",required=True)
    for name in ("plan","render","status"):
        s=sub.add_parser(name);s.add_argument("manifest",type=Path);s.add_argument("--assets",type=Path,required=True)
        if name in ("render","status"):
            s.add_argument("--output",type=Path,required=True);s.add_argument("--checkpoint-dir",type=Path)
        if name=="render":
            s.add_argument("--budget-seconds",type=int)
            s.add_argument("--command-timeout",type=int,default=1800)
            s.add_argument("--attempts",type=int,choices=(1,2,3),default=1)
    r=sub.add_parser("reclock");r.add_argument("manifest",type=Path)
    r.add_argument("--assets",type=Path,required=True);r.add_argument("--master",required=True)
    r.add_argument("--caption-mode",choices=("off","phrase","karaoke"),required=True)
    r.add_argument("--output",type=Path,required=True)
    doctor=sub.add_parser("doctor");doctor.add_argument("--phonetic-model",type=Path);doctor.add_argument("--asr-model-dir",type=Path);doctor.add_argument("--asr-manifest",type=Path);sub.add_parser("gate")
    d=sub.add_parser("analyze");d.add_argument("file",type=Path)
    a=sub.add_parser("align");a.add_argument("audio",type=Path);a.add_argument("lyrics",type=Path)
    group=a.add_mutually_exclusive_group(required=True);group.add_argument("--transcript",type=Path);group.add_argument("--model-dir",type=Path)
    a.add_argument("--command-timeout",type=int,default=1200);a.add_argument("--language",default="es");a.add_argument("--output",type=Path,required=True)
    for name in ("karaoke-import","karaoke-draft","karaoke-editor","karaoke-finalize"):
        cmd=sub.add_parser(name);cmd.add_argument("audio",type=Path)
        if name=="karaoke-import":
            cmd.add_argument("--input",type=Path,required=True);cmd.add_argument("--format",choices=("generic","scribe","whisperx"),required=True)
            cmd.add_argument("--confirm-source",action="store_true")
        else:
            cmd.add_argument("lyrics",type=Path)
            if name=="karaoke-draft":
                inputs=cmd.add_mutually_exclusive_group();inputs.add_argument("--transcript",type=Path);inputs.add_argument("--model-dir",type=Path)
                cmd.add_argument("--language",default="es");cmd.add_argument("--command-timeout",type=int,default=1200)
            elif name=="karaoke-editor":cmd.add_argument("--draft",type=Path)
            else:
                cmd.add_argument("draft",type=Path);cmd.add_argument("--allow-partial",action="store_true")
        cmd.add_argument("--output",type=Path,required=True)
    check=sub.add_parser("karaoke-phonetic-preflight")
    check.add_argument("audio",type=Path);check.add_argument("lyrics",type=Path)
    check.add_argument("--model-dir",type=Path);check.add_argument("--pronunciations",type=Path)
    phon=sub.add_parser("karaoke-phonetic")
    phon.add_argument("audio",type=Path);phon.add_argument("lyrics",type=Path)
    phon.add_argument("--model-dir",type=Path,required=True)
    phon.add_argument("--checkpoint-dir",type=Path)
    phon.add_argument("--pronunciations",type=Path)
    phon.add_argument("--threads",type=int,choices=range(1,9),default=4)
    phon.add_argument("--budget-seconds",type=int)
    phon.add_argument("--command-timeout",type=int,default=1200)
    phon.add_argument("--output",type=Path,required=True)
    local=sub.add_parser("karaoke-local")
    local.add_argument("audio",type=Path);local.add_argument("lyrics",type=Path)
    local.add_argument("--model-dir",type=Path);local.add_argument("--pronunciations",type=Path)
    local.add_argument("--transcript",type=Path);local.add_argument("--asr-model-dir",type=Path);local.add_argument("--asr-manifest",type=Path);local.add_argument("--language",default="es")
    local.add_argument("--checkpoint-dir",type=Path);local.add_argument("--threads",type=int,choices=range(1,9),default=4)
    local.add_argument("--budget-seconds",type=int);local.add_argument("--command-timeout",type=int,default=1200)
    local.add_argument("--output",type=Path,required=True);local.add_argument("--editor",type=Path)
    trans=sub.add_parser("transcribe-local");trans.add_argument("audio",type=Path)
    trans.add_argument("--asr-model-dir",type=Path,required=True);trans.add_argument("--asr-manifest",type=Path,required=True)
    trans.add_argument("--language",default="es");trans.add_argument("--checkpoint-dir",type=Path)
    trans.add_argument("--budget-seconds",type=int);trans.add_argument("--command-timeout",type=int,default=1200);trans.add_argument("--output",type=Path,required=True)
    trans.add_argument("--chunk-seconds",type=int,default=30);trans.add_argument("--voice-focus",action="store_true")
    local.add_argument("--asr-chunk-seconds",type=int,default=30);local.add_argument("--voice-focus",action="store_true")
    focus=sub.add_parser("voice-focus");focus.add_argument("audio",type=Path);focus.add_argument("--output",type=Path,required=True)
    metrics=sub.add_parser("alignment-metrics");metrics.add_argument("audio",type=Path);metrics.add_argument("reference",type=Path);metrics.add_argument("candidate",type=Path)
    tpl=sub.add_parser("academy-template");tpl.add_argument("--kind",choices=("tutorial","microlearning","explanation"),required=True);tpl.add_argument("--title",required=True);tpl.add_argument("--duration",type=float,required=True);tpl.add_argument("--output",type=Path,required=True)
    pkg=sub.add_parser("academy-package");pkg.add_argument("delivery",type=Path);pkg.add_argument("--format",choices=("horizontal","vertical","square"));pkg.add_argument("--output",type=Path,required=True)
    xapi=sub.add_parser("academy-xapi");xapi.add_argument("progress",type=Path);xapi.add_argument("--account",required=True);xapi.add_argument("--account-homepage",required=True);xapi.add_argument("--activity",required=True);xapi.add_argument("--output",type=Path,required=True)
    batch=sub.add_parser("batch-run");batch.add_argument("manifest",type=Path);batch.add_argument("--workspace",type=Path,required=True);batch.add_argument("--journal",type=Path,required=True);batch.add_argument("--budget-seconds",type=int);batch.add_argument("--command-timeout",type=int,default=1200);batch.add_argument("--continue-on-error",action="store_true")
    bs=sub.add_parser("batch-status");bs.add_argument("--journal",type=Path,required=True)
    m=sub.add_parser("menu");m.add_argument("manifest",type=Path);m.add_argument("--output",type=Path,required=True)
    for name in ("project-init","project-revise","project-run","project-status","project-pack","project-restore","project-export"):
        cmd=sub.add_parser(name);cmd.add_argument("--project",type=Path,required=True)
        if name in ("project-init","project-revise"):cmd.add_argument("manifest",type=Path)
        if name=="project-init":cmd.add_argument("--extra",action="append",default=[])
        if name in ("project-init","project-restore"):cmd.add_argument("--assets",type=Path,required=name=="project-init")
        if name in ("project-pack","project-export"):cmd.add_argument("--output",type=Path,required=True)
        if name=="project-pack":cmd.add_argument("--mode",choices=("full","checkpoints"),default="full")
        if name=="project-restore":cmd.add_argument("bundle",type=Path)
        if name=="project-status":
            cmd.add_argument("--verify",action="store_true");cmd.add_argument("--html",type=Path)
        if name=="project-run":
            cmd.add_argument("--budget-seconds",type=int);cmd.add_argument("--command-timeout",type=int,default=1800)
            cmd.add_argument("--attempts",type=int,choices=(1,2,3),default=1)
    imp=sub.add_parser("stock-import");imp.add_argument("file",type=Path);imp.add_argument("--assets",type=Path,required=True);imp.add_argument("--catalog",type=Path,required=True);imp.add_argument("--metadata",type=Path,required=True)
    ss=sub.add_parser("stock-search");ss.add_argument("provider",choices=("pixabay","pexels"));ss.add_argument("query");ss.add_argument("--cache",type=Path,required=True);ss.add_argument("--output",type=Path,required=True);ss.add_argument("--allow-network",action="store_true")
    sd=sub.add_parser("stock-download");sd.add_argument("candidates",type=Path);sd.add_argument("--id",required=True);sd.add_argument("--format",choices=("horizontal","vertical","square"),required=True);sd.add_argument("--metadata",type=Path,required=True);sd.add_argument("--assets",type=Path,required=True);sd.add_argument("--catalog",type=Path,required=True);sd.add_argument("--allow-network",action="store_true")
    sg=sub.add_parser("stock-suggest");sg.add_argument("brief",type=Path);sg.add_argument("--assets",type=Path,required=True);sg.add_argument("--catalog",required=True);sg.add_argument("--master");sg.add_argument("--output",type=Path,required=True);sg.add_argument("--skip-scene-detection",action="store_true")
    sa=sub.add_parser("stock-approve");sa.add_argument("draft",type=Path);sa.add_argument("--assets",type=Path,required=True);sa.add_argument("--format",choices=("horizontal","vertical","square"),required=True);sa.add_argument("--confirm-review",action="store_true");sa.add_argument("--output",type=Path,required=True)
    geo=sub.add_parser("geo-render");geo.add_argument("manifest",type=Path);geo.add_argument("--assets",type=Path,required=True);geo.add_argument("--output",type=Path,required=True);geo.add_argument("--checkpoint-dir",type=Path);geo.add_argument("--budget-seconds",type=int)
    three=sub.add_parser("render-3d");three.add_argument("manifest",type=Path);three.add_argument("--output",type=Path,required=True)
    three.add_argument("--start",type=int,default=0);three.add_argument("--end",type=int)
    three.add_argument("--chunk",type=int,default=30);three.add_argument("--frames-only",action="store_true")
    lab=sub.add_parser("lab-3d");lab.add_argument("manifest",type=Path);lab.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    try:
        if args.command=="lab-3d":
            from studio.three.interactive import export
            result=export(load(args.manifest),args.output)
        elif args.command=="render-3d":
            from studio.three.bridge import run
            result=run(load(args.manifest),args.output,start=args.start,end=args.end,chunk=args.chunk,assemble=not args.frames_only)
        elif args.command=="stock-import":
            from studio.stock_catalog import register
            result=register(args.file,args.assets,args.catalog,load(args.metadata))
        elif args.command=="stock-search":
            from studio.stock_providers import search
            from studio.checkpoint import atomic_json
            if args.output.exists():raise ValueError("candidate output exists")
            doc=search(args.provider,args.query,args.cache,args.allow_network);args.output.parent.mkdir(parents=True,exist_ok=True);atomic_json(args.output,doc);result={"output":str(args.output),"count":len(doc["candidates"]),"cached":doc["cached"],"review_required":True}
        elif args.command=="stock-download":
            from studio.stock_providers import download
            result=download(load(args.candidates),args.id,args.format,load(args.metadata),args.assets,args.catalog,args.allow_network)
        elif args.command in ("stock-suggest","stock-approve"):
            from studio.stock_edit import suggest,approve
            from studio.checkpoint import atomic_json
            if args.output.exists():raise ValueError("output exists")
            obj=suggest(load(args.brief),args.assets,args.catalog,args.master,not args.skip_scene_detection) if args.command=="stock-suggest" else approve(load(args.draft),args.format,args.assets,args.confirm_review)
            args.output.parent.mkdir(parents=True,exist_ok=True);atomic_json(args.output,obj);result={"output":str(args.output),"review_required":args.command=="stock-suggest"}
        elif args.command=="geo-render":
            from studio.geo_render import generate
            from studio.execution import RenderPaused
            if args.budget_seconds is not None and not 1<=args.budget_seconds<=86400:raise ValueError("invalid geo budget")
            try:result=generate(load(args.manifest),args.assets,args.output,args.checkpoint_dir,args.budget_seconds)
            except RenderPaused as exc:print(json.dumps({"state":"paused","message":str(exc)}));return 75
        elif args.command=="gate":
            from studio.gate import evaluate
            result=evaluate();print(json.dumps(result,indent=2));return 0 if result["stable_approved"] else 1
        elif args.command=="doctor":
            from studio.capabilities import doctor
            result=doctor(args.phonetic_model,args.asr_model_dir,args.asr_manifest)
        elif args.command.startswith("project-"):
            from studio import project
            if args.command=="project-init":result=project.initialize(args.manifest,args.assets,args.project,args.extra)
            elif args.command=="project-revise":result=project.revise(args.project,args.manifest)
            elif args.command=="project-status":
                result=project.project_status(args.project,args.verify)
                if args.html:
                    from studio.monitor import write_snapshot
                    write_snapshot(result,args.html)
            elif args.command=="project-pack":
                from studio.bundle import pack
                result=pack(args.project,args.output,args.mode)
            elif args.command=="project-restore":
                from studio.bundle import restore
                result=restore(args.bundle,args.project,args.assets)
            elif args.command=="project-export":result=project.export_verified(args.project,args.output)
            else:
                from studio.execution import policy,RenderPaused
                if args.budget_seconds is not None and not 1<=args.budget_seconds<=86400:
                    raise ValueError("budget seconds outside 1–86400")
                try:
                    with policy(args.command_timeout):
                        result=project.run_project(args.project,budget_seconds=args.budget_seconds,attempts=args.attempts)
                except RenderPaused as exc:
                    print(json.dumps({"state":"paused","message":str(exc)}));return 75
        elif args.command=="reclock":
            from studio.music_clock import reclock
            from studio.checkpoint import atomic_json
            draft,result=reclock(load(args.manifest),args.assets,args.master,args.caption_mode)
            if args.output.exists():raise ValueError("clock draft output already exists")
            args.output.parent.mkdir(parents=True,exist_ok=True)
            atomic_json(args.output,draft)
            result["draft"]=str(args.output)
        elif args.command=="analyze":
            from studio.analysis import diagnostics
            result=diagnostics(args.file)
        elif args.command=="align":
            from studio.lyrics import align,read_json
            from studio.checkpoint import atomic_json
            if args.transcript:transcript=read_json(args.transcript)
            else:
                import sys
                from studio.execution import command,policy
                with policy(args.command_timeout):
                    transcript=json.loads(command([sys.executable,"-m","studio.asr_worker",args.audio,args.model_dir,args.language]))
            result=align(args.audio,args.lyrics,transcript)
            if args.output.exists():raise ValueError("alignment output already exists")
            args.output.parent.mkdir(parents=True,exist_ok=True);atomic_json(args.output,result)
        elif args.command=="karaoke-phonetic-preflight":
            from studio.phonetic_pipeline import preflight_local
            from studio.lyrics import read_json
            result=preflight_local(args.audio,args.lyrics,read_json(args.pronunciations) if args.pronunciations else None,args.model_dir)
        elif args.command=="karaoke-phonetic":
            import sys
            from studio.execution import command,policy,CommandTimeout
            from studio.checkpoint import atomic_json,cache_root
            if args.output.exists():raise ValueError("karaoke output already exists")
            if args.budget_seconds is not None and not 1<=args.budget_seconds<=3600:
                raise ValueError("phonetic budget outside 1–3600")
            cache=cache_root(args.output,args.checkpoint_dir)
            worker=[sys.executable,"-m","studio.phonetic_worker",args.audio,args.lyrics,args.model_dir,cache,"--threads",args.threads]
            if args.pronunciations:worker+=["--pronunciations",args.pronunciations]
            if args.budget_seconds:worker+=["--budget-seconds",args.budget_seconds]
            try:
                with policy(args.command_timeout):
                    draft=json.loads(command(worker,forward_phonetic=True))
            except CommandTimeout as exc:
                print(json.dumps({"state":"paused","message":str(exc),"checkpoint_dir":str(cache)}));return 75
            if draft.get("state")=="paused":
                print(json.dumps({**draft,"checkpoint_dir":str(cache)}));return 75
            args.output.parent.mkdir(parents=True,exist_ok=True);atomic_json(args.output,draft)
            result={"output":str(args.output),"total_words":draft["total_words"],
                    "phonetic_matches":draft["phonetic_matches"],"review_required":True,
                    "checkpoint_dir":str(cache)}
        elif args.command=="karaoke-local":
            from studio.local_karaoke import prepare
            from studio.karaoke import editor_html
            from studio.checkpoint import atomic_json,cache_root
            from studio.execution import RenderPaused
            if args.output.exists() or (args.editor and (args.editor.exists() or args.editor.resolve()==args.output.resolve())):
                raise ValueError("local karaoke output already exists or overlaps editor")
            cache=cache_root(args.output,args.checkpoint_dir)
            if args.editor and (args.editor.resolve().is_relative_to(cache) or cache.is_relative_to(args.editor.resolve())):
                raise ValueError("editor and checkpoint directory must be disjoint")
            try:
                draft=prepare(args.audio,args.lyrics,cache,model_dir=args.model_dir,pronunciations=args.pronunciations,
                    threads=args.threads,budget_seconds=args.budget_seconds,command_timeout=args.command_timeout,
                    transcript=args.transcript,asr_model_dir=args.asr_model_dir,asr_manifest=args.asr_manifest,language=args.language,asr_chunk_seconds=args.asr_chunk_seconds,voice_focus=args.voice_focus)
            except RenderPaused as exc:
                print(json.dumps({"state":"paused","message":str(exc),"checkpoint_dir":str(cache)}));return 75
            args.output.parent.mkdir(parents=True,exist_ok=True);atomic_json(args.output,draft)
            if args.editor:editor_html(args.audio,args.lyrics,draft,args.editor)
            result={"output":str(args.output),"editor":str(args.editor) if args.editor else None,
                    "total_words":draft["total_words"],"phonetic_matches":draft.get("phonetic_matches",0),
                    "observed_matches":draft.get("observed_matches",0),
                    "acoustic_events":len(draft["acoustic_guide"]["events"]),
                    "local_preparation":draft["local_preparation"],"checkpoint_dir":str(cache)}
        elif args.command=="transcribe-local":
            from studio.asr_chunks import transcribe_blocks
            from studio.checkpoint import atomic_json,cache_root
            from studio.execution import RenderPaused,policy
            if args.output.exists():raise ValueError("transcript output already exists")
            cache=cache_root(args.output,args.checkpoint_dir)
            try:
                with policy(args.command_timeout):obj,stats=transcribe_blocks(args.audio,args.asr_model_dir,args.asr_manifest,cache,args.language,args.budget_seconds,args.chunk_seconds,args.voice_focus)
            except RenderPaused as exc:
                print(json.dumps({"state":"paused","message":str(exc),"checkpoint_dir":str(cache)}));return 75
            args.output.parent.mkdir(parents=True,exist_ok=True);atomic_json(args.output,obj)
            result={"output":str(args.output),"words":len(obj["words"]),"checkpoint":stats,"review_required":True}
        elif args.command=="voice-focus":
            from studio.audio_focus import prepare
            result=prepare(args.audio,args.output)
        elif args.command=="alignment-metrics":
            from studio.alignment_metrics import evaluate
            from studio.lyrics import read_json
            result=evaluate(args.audio,read_json(args.reference),read_json(args.candidate))
        elif args.command.startswith("karaoke-"):
            from studio import karaoke
            from studio.lyrics import read_json
            from studio.checkpoint import atomic_json
            if args.output.exists():raise ValueError("karaoke output already exists")
            if args.command=="karaoke-import":
                obj=karaoke.import_words(args.audio,read_json(args.input),args.format,args.confirm_source)
            elif args.command=="karaoke-draft":
                transcript=read_json(args.transcript) if args.transcript else None
                if args.model_dir:
                    import sys
                    from studio.execution import command,policy
                    with policy(args.command_timeout):
                        transcript=json.loads(command([sys.executable,"-m","studio.asr_worker",args.audio,args.model_dir,args.language]))
                obj=karaoke.make_draft(args.audio,args.lyrics,transcript)
            elif args.command=="karaoke-editor":
                obj=read_json(args.draft) if args.draft else karaoke.make_draft(args.audio,args.lyrics)
                karaoke.editor_html(args.audio,args.lyrics,obj,args.output)
            else:
                obj=karaoke.finalize(args.audio,args.lyrics,read_json(args.draft),args.allow_partial)
            if args.command!="karaoke-editor":
                args.output.parent.mkdir(parents=True,exist_ok=True);atomic_json(args.output,obj)
            result={"output":str(args.output),"total_words":obj.get("total_words"),"observed_matches":obj.get("observed_matches"),
                    "matched_words":obj.get("matched_words"),"unresolved_phrases":len(obj["unresolved"]) if "unresolved" in obj else None}
        elif args.command=="batch-run":
            from studio.batch import run
            result=run(load(args.manifest),args.workspace,args.journal,args.budget_seconds,args.command_timeout,args.continue_on_error)
            print(json.dumps(result,indent=2,ensure_ascii=False));return {"complete":0,"paused":75}.get(result["state"],2)
        elif args.command=="batch-status":
            result=load(args.journal/"batch-state.json")
        elif args.command=="academy-package":
            from studio.academy_lms import package
            result=package(args.delivery,args.output,args.format)
        elif args.command=="academy-xapi":
            from studio.academy_lms import xapi
            from studio.checkpoint import atomic_json
            if args.output.exists():raise ValueError("xAPI output already exists")
            args.output.parent.mkdir(parents=True,exist_ok=True);atomic_json(args.output,xapi(load(args.progress),args.account,args.account_homepage,args.activity));result={"output":str(args.output),"sent":False}
        elif args.command=="academy-template":
            from studio.academy_content import template
            from studio.checkpoint import atomic_json
            if args.output.exists():raise ValueError("template output already exists")
            args.output.parent.mkdir(parents=True,exist_ok=True);atomic_json(args.output,template(args.kind,args.title,args.duration));result={"output":str(args.output)}
        elif args.command=="menu":
            from studio.menu import generate
            generate(load(args.manifest),args.output);result={"menu":str(args.output)}
        else:
            plan=resolve(load(args.manifest),args.assets)
            if args.command=="plan":result={"plan":plan,"sources":preflight(plan,args.assets)}
            elif args.command=="status":
                from studio.checkpoint import status,cache_root,signature
                result=status(cache_root(args.output,args.checkpoint_dir),signature(plan,preflight(plan,args.assets),BRAND))
            else:
                from studio.execution import policy,RenderPaused
                if args.budget_seconds is not None and not 1<=args.budget_seconds<=86400:
                    raise ValueError("budget seconds outside 1–86400")
                try:
                    with policy(args.command_timeout):
                        result=render(plan,args.assets,args.output,args.checkpoint_dir,
                                      budget_seconds=args.budget_seconds,attempts=args.attempts)
                except RenderPaused as exc:
                    print(json.dumps({"state":"paused","message":str(exc)}))
                    return 75
        print(json.dumps(result,indent=2,ensure_ascii=False))
    except KeyboardInterrupt:
        p.exit(130,"Studio: interrupted; verified checkpoints retained\n")
    except (ValueError,OSError,RuntimeError,TypeError,KeyError) as e:
        p.exit(2,f"Studio: {e}\n")

if __name__=="__main__":raise SystemExit(main())
