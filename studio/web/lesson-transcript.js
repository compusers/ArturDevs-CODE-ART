"use strict";
// A single clock and the same guarded seek used by chapters.
window.STUDIO_TRANSCRIPT=(data,video,seek)=>{
  const $=id=>document.getElementById(id), cues=data.transcript||[];
  if(!cues.length)return ()=>{};
  const toggle=$("transcript-toggle"), panel=$("transcript"), search=$("transcript-search"), list=$("transcript-cues");
  toggle.hidden=false;
  toggle.addEventListener("click",()=>{
    panel.hidden=!panel.hidden;
    toggle.textContent=panel.hidden?"Mostrar transcripción":"Ocultar transcripción";
    toggle.setAttribute("aria-expanded",String(!panel.hidden));
    if(!panel.hidden){search.focus();sync();}
  });
  const normalize=s=>s.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();
  const rows=cues.map(cue=>{
    const button=document.createElement("button"), stamp=document.createElement("span");
    button.className="transcript-cue";stamp.className="cue-time";
    stamp.textContent=Math.floor(cue.start/60)+":"+String(Math.floor(cue.start%60)).padStart(2,"0");
    button.append(stamp);
    const text=document.createElement("span"), words=[];
    if(cue.words?.length){
      cue.words.forEach((w,i)=>{
        const span=document.createElement("span");span.textContent=(i?" ":"")+w.text;
        text.append(span);words.push(span);
      });
    }else text.textContent=cue.text;
    button.append(text);button.addEventListener("click",()=>seek(cue.start));list.append(button);
    return {button,words};
  });
  search.addEventListener("input",()=>{
    const query=normalize(search.value.trim());let count=0;
    cues.forEach((c,i)=>{rows[i].button.hidden=!normalize(c.text).includes(query);if(!rows[i].button.hidden)count++;});
    $("transcript-count").textContent=count+" de "+cues.length+" fragmentos";
  });
  $("transcript-count").textContent=cues.length+" fragmentos";
  let lastCue=-1,lastWord=-1;
  function sync(){
    if(panel.hidden)return;
    const t=video.currentTime;let lo=0,hi=cues.length;
    while(lo<hi){const mid=(lo+hi)>>1;if(cues[mid].start<=t)lo=mid+1;else hi=mid;}
    const i=lo>0&&t<cues[lo-1].end?lo-1:-1;
    const w=i<0?-1:(cues[i].words||[]).findIndex(x=>Number.isFinite(x.end)&&x.time<=t&&t<x.end);
    if(i===lastCue&&w===lastWord)return;
    if(lastCue>=0){
      rows[lastCue].button.removeAttribute("aria-current");
      if(lastWord>=0)rows[lastCue].words[lastWord].className="";
    }
    if(i>=0){
      rows[i].button.setAttribute("aria-current","true");
      if(w>=0)rows[i].words[w].className="active-word";
    }
    lastCue=i;lastWord=w;
  }
  // Higher precision during real playback; timeupdate remains the fallback.
  if(typeof video.requestVideoFrameCallback==="function"){
    const tick=()=>{sync();video.requestVideoFrameCallback(tick);};
    video.requestVideoFrameCallback(tick);
  }
  return sync;
};
