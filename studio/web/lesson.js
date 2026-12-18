"use strict";
(() => {
  const data=window.STUDIO_LESSON, $=id=>document.getElementById(id);
  const video=$("video"), completed=new Set(), store=window.STUDIO_STATE(data), saved=store.read();
  let active=-1, lastSave=-5, finished=false;
  $("title").textContent=data.title; video.src=data.video;
  if(data.captions){const track=document.createElement("track");track.kind="subtitles";track.srclang="es";track.label="Español";track.src="captions.vtt";video.append(track);}
  const button=(text,callback)=>{const b=document.createElement("button");b.textContent=text;b.addEventListener("click",callback);return b;};
  const update=()=>{$("progress").max=Math.max(1,data.questions.length);$("progress").value=completed.size;$("count").textContent=completed.size+" de "+data.questions.length+" actividades";};
  function persist(force=false){
    const t=video.currentTime;
    if(!force&&Math.abs(t-lastSave)<5)return;
    lastSave=t;
    const ok=store.save({position:t,completed:[...completed],finished});
    $("save-status").textContent=ok?(store.hosted?"Progreso enviado al LMS.":"Progreso guardado en este dispositivo."):"Progreso solo en esta sesión.";
  }
  function show(i){
    active=i;video.pause();const q=data.questions[i];$("quiz").hidden=false;
    $("prompt").textContent=q.prompt;$("feedback").textContent="";$("continue").hidden=true;$("remediation").hidden=true;$("options").replaceChildren();
    q.options.forEach((option,index)=>$("options").append(button(option,()=>{
      if(index!==q.correct){
        $("feedback").textContent="Inténtalo otra vez.";
        $("remediation").hidden=typeof q.remediation!=="number";return;
      }
      completed.add(i);$("feedback").textContent=q.feedback;$("continue").hidden=false;$("remediation").hidden=true;
      $("options").querySelectorAll("button").forEach(b=>b.disabled=true);update();persist(true);$("continue").focus();
    })));$("prompt").focus();
  }
  function seek(time){
    if(active>=0)return;
    const missed=data.questions.findIndex((q,i)=>!completed.has(i)&&q.time<=time);
    if(missed>=0){video.currentTime=data.questions[missed].time;show(missed);}
    else video.currentTime=time;
  }
  $("continue").addEventListener("click",()=>{
    if(active<0||!completed.has(active))return;
    const next=data.questions[active].next;active=-1;$("quiz").hidden=true;
    if(typeof next==="number")seek(next);
    if(active<0){video.focus();video.play().catch(()=>{});}
  });
  $("remediation").addEventListener("click",()=>{
    if(active<0)return;const target=data.questions[active].remediation;
    if(typeof target!=="number")return;
    active=-1;$("quiz").hidden=true;seek(target);
    if(active<0)video.play().catch(()=>{});
  });
  const syncTranscript=window.STUDIO_TRANSCRIPT(data,video,seek),syncContext=window.STUDIO_CONTEXT(data,video,seek);
  (data.objectives||[]).forEach(x=>{const li=document.createElement("li");li.textContent=x;$("objective-list").append(li);});
  $("objectives").hidden=!(data.objectives||[]).length;
  data.chapters.forEach(c=>$("chapters").append(button(Math.floor(c.time/60)+":"+String(Math.floor(c.time%60)).padStart(2,"0")+" · "+c.title,()=>seek(c.time))));
  $("resume").hidden=!(saved&&(saved.position>0||saved.completed.length));
  let resumePending=!$("resume").hidden;
  $("resume").addEventListener("click",()=>{
    if(!saved)return;
    resumePending=false;saved.completed.forEach(i=>completed.add(i));finished=saved.finished;
    $("resume").hidden=true;seek(saved.position);update();persist(true);
  });
  video.addEventListener("play",()=>{if(active>=0)video.pause();else if(resumePending){resumePending=false;$("resume").hidden=true;}});
  video.addEventListener("timeupdate",()=>{
    if(active<0){const i=data.questions.findIndex((q,n)=>!completed.has(n)&&q.time<=video.currentTime+.04);if(i>=0){video.currentTime=data.questions[i].time;show(i);}}
    syncTranscript();syncContext();
    $("status").textContent=Math.floor(video.currentTime)+" s · "+(Number.isFinite(video.duration)?Math.floor(video.duration)+" s":"");
    if(!resumePending)persist();
  });
  video.addEventListener("seeking",()=>{if(active>=0&&Math.abs(video.currentTime-data.questions[active].time)>.1)video.currentTime=data.questions[active].time;});
  video.addEventListener("pause",()=>{if(!resumePending)persist(true);});
  video.addEventListener("ended",()=>{finished=completed.size===data.questions.length;persist(true);});
  $("reset").addEventListener("click",()=>{
    video.pause();active=-1;completed.clear();finished=false;resumePending=false;$("resume").hidden=true;$("quiz").hidden=true;
    video.currentTime=0;store.clear();syncTranscript();syncContext();update();persist(true);
  });
  $("export-progress").addEventListener("click",()=>{
    if(resumePending){$("save-status").textContent="Retoma o reinicia la lección antes de exportar.";return;}
    const snapshot={schema:1,lesson_id:data.lesson_id,duration:data.duration,position:video.currentTime,
      completed:[...completed],question_count:data.questions.length,finished,snapshot_at:new Date().toISOString()};
    const url=URL.createObjectURL(new Blob([JSON.stringify(snapshot,null,2)],{type:"application/json"}));
    const link=document.createElement("a");link.href=url;link.download="lesson-progress.json";link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  });
  $("save-status").textContent=store.available()?(store.hosted?"Progreso gestionado por LMS.":"Progreso local disponible."):"Progreso solo en esta sesión.";
  update();
})();
