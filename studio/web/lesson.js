"use strict";
(() => {
  const data=window.STUDIO_LESSON, $=id=>document.getElementById(id);
  const video=$("video"), completed=new Set();
  let active=-1, previous=0;
  $("title").textContent=data.title; video.src=data.video;
  if(data.captions){const track=document.createElement("track");track.kind="subtitles";track.srclang="es";track.label="Español";track.src="captions.vtt";video.append(track);}
  const update=()=>{$("progress").max=Math.max(1,data.questions.length);$("progress").value=completed.size;$("count").textContent=completed.size+" de "+data.questions.length+" actividades";};
  const button=(text,callback)=>{const b=document.createElement("button");b.textContent=text;b.addEventListener("click",callback);return b;};
  const show=i=>{
    active=i;video.pause();const q=data.questions[i];$("quiz").hidden=false;
    $("prompt").textContent=q.prompt;$("feedback").textContent="";$("continue").hidden=true;$("options").replaceChildren();
    q.options.forEach((option,index)=>$("options").append(button(option,()=>{
      if(index!==q.correct){$("feedback").textContent="Inténtalo otra vez.";return;}
      completed.add(i);$("feedback").textContent=q.feedback;$("continue").hidden=false;
      $("options").querySelectorAll("button").forEach(b=>b.disabled=true);update();$("continue").focus();
    })));$("prompt").focus();
  };
  $("continue").addEventListener("click",()=>{if(active<0||!completed.has(active))return;active=-1;$("quiz").hidden=true;video.focus();video.play().catch(()=>{});});
  function seek(time){if(active>=0)return; const missed=data.questions.findIndex((q,i)=>!completed.has(i)&&q.time<=time);if(missed>=0){video.currentTime=data.questions[missed].time;show(missed);}else video.currentTime=time;}
  const syncTranscript=window.STUDIO_TRANSCRIPT(data,video,seek);
  data.chapters.forEach(c=>$("chapters").append(button(Math.floor(c.time/60)+":"+String(Math.floor(c.time%60)).padStart(2,"0")+" · "+c.title,()=>seek(c.time))));
  video.addEventListener("play",()=>{if(active>=0)video.pause();});
  video.addEventListener("timeupdate",()=>{
    if(active<0){const i=data.questions.findIndex((q,n)=>!completed.has(n)&&q.time<=video.currentTime+.04);if(i>=0){video.currentTime=data.questions[i].time;show(i);}}
    previous=video.currentTime;syncTranscript();
    $("status").textContent=Math.floor(previous)+" s · "+(Number.isFinite(video.duration)?Math.floor(video.duration)+" s":"");
  });
  video.addEventListener("seeking",()=>{if(active>=0&&Math.abs(video.currentTime-data.questions[active].time)>.1)video.currentTime=data.questions[active].time;});
  $("reset").addEventListener("click",()=>{video.pause();active=-1;completed.clear();$("quiz").hidden=true;video.currentTime=0;syncTranscript();update();});
  update();
})();
