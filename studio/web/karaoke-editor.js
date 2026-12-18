"use strict";
const el=id=>document.getElementById(id);
const original=JSON.parse(el("draft").textContent);
let draft=JSON.parse(JSON.stringify(original)), selectedLine=0,selectedWord=0,verified=false,objectUrl=null,loadedFile=null;
const player=el("audio"), audioHash=original.audio_sha256, duration=original.audio_duration;
const guide=original.acoustic_guide;
const events=guide?.audio_sha256===audioHash&&guide.word_alignment===false&&Array.isArray(guide.events)?guide.events.filter(e=>e?.kind==="spectral_onset"&&typeof e.time==="number"&&Number.isFinite(e.time)&&e.time>=0&&e.time<=duration).map(e=>e.time):[];
const finite=v=>typeof v==="number"&&Number.isFinite(v)&&v>=0&&v<=duration;
const validWord=w=>finite(w.start)&&finite(w.end)&&w.end-w.start>=.01-1e-9&&["observed","manual","phonetic"].includes(w.source);
const round=t=>Math.round(t*1000)/1000;
function validLine(line){return line.words.every((w,i)=>validWord(w)&&(i===0||line.words[i-1].end<=w.start));}
function current(){return draft.lines[selectedLine].words[selectedWord];}
function status(text,error=false){el("editor-status").textContent=text;el("editor-status").className=error?"error":"ok";}
function select(i,j){selectedLine=i;selectedWord=j;const w=current();el("start").value=w.start??"";el("end").value=w.end??"";render();}
function makeButton(label,fn){const b=document.createElement("button");b.type="button";b.textContent=label;b.onclick=fn;return b;}
function render(){
 const reviewed=draft.lines.filter(x=>x.reviewed&&validLine(x)).length, marked=draft.lines.flatMap(x=>x.words).filter(validWord).length;
 el("progress").max=draft.lines.length;el("progress").value=reviewed;
 el("progress-label").textContent=reviewed+" / "+draft.lines.length+" frases revisadas · "+marked+" / "+draft.total_words+" palabras con tiempos";
 const root=el("lines"),scroll=root.scrollTop;root.replaceChildren();
 draft.lines.forEach((line,i)=>{const row=document.createElement("div");row.className="phrase"+(i===selectedLine?" selected":"")+(line.reviewed?" reviewed":"");
 const words=document.createElement("div");words.className="words";
 line.words.forEach((w,j)=>{const b=makeButton(w.text,()=>select(i,j));b.className=(validWord(w)?"timed ":"")+(i===selectedLine&&j===selectedWord?"active":"");if(w.source==="phonetic"){b.className+=" candidate";b.title="Candidato fonético · evidencia "+Math.round(w.confidence*100)+"% (no calibrada)";}b.setAttribute("aria-pressed",String(i===selectedLine&&j===selectedWord));words.append(b);});
 row.append(words);root.append(row);});root.scrollTop=scroll;
 el("selected").textContent="Frase "+(selectedLine+1)+" · "+current().text+(current().source==="phonetic"?" · candidato fonético, requiere escucha":"");
 ["mark-start","mark-end","play-line","back","forward","review","apply"].forEach(k=>el(k).disabled=!verified);
 if(el("acoustic-guide")){
  el("acoustic-guide").hidden=!guide;
  el("acoustic-summary").textContent=events.length+" eventos acústicos detectados · navegación orientativa";
  ["acoustic-prev","acoustic-next"].forEach(k=>el(k).disabled=!verified||!events.length);
 }
 preview();
}
function preview(){
 const t=player.currentTime||0;el("clock").textContent=t.toFixed(3)+" s";
 const active=draft.lines.find(line=>validLine(line)&&line.words[0].start<=t&&t<line.words.at(-1).end);
 const line=active||draft.lines[selectedLine];const root=el("preview");root.replaceChildren();
 line.words.forEach(w=>{const s=document.createElement("span");s.textContent=w.text;if(active&&validWord(w)){if(t>=w.end)s.className="sung";else if(t>=w.start){s.className="active";s.style.setProperty("--sweep",(100*(t-w.start)/(w.end-w.start)).toFixed(2)+"%");}}root.append(s);});
}
function checkReview(i){
 const line=draft.lines[i];if(!validLine(line))throw Error("Completa los tiempos de cada palabra sin superposición.");
 for(let j=0;j<draft.lines.length;j++){if(j===i||!draft.lines[j].reviewed||!validLine(draft.lines[j]))continue;
  const other=draft.lines[j];if(j<i&&other.words.at(-1).end>line.words[0].start||j>i&&line.words.at(-1).end>other.words[0].start)throw Error("La frase se superpone con otra revisada.");
 }
}
function move(delta){let i=selectedLine,j=selectedWord+delta;if(j<0){if(i===0)return;i--;j=draft.lines[i].words.length-1;}else if(j>=draft.lines[i].words.length){if(i===draft.lines.length-1)return;i++;j=0;}select(i,j);}
function setTime(field){if(!verified)return;el(field).value=round(player.currentTime);}
function apply(){
 if(!verified){status("Verifica y escucha el audio antes de editar.",true);return;}
 if(el("start").value===""||el("end").value===""){status("Marca inicio y fin.",true);return;}
 const s=Number(el("start").value),e=Number(el("end").value);
 if(!finite(s)||!finite(e)||e-s<.01-1e-9){status("El fin debe superar el inicio y estar dentro del audio.",true);return;}
 Object.assign(current(),{start:s,end:e,source:"manual"});delete current().confidence;delete current().phone_coverage;delete current().reason;draft.lines[selectedLine].reviewed=false;status("Tiempos guardados en borrador.");render();
}
el("audio-file").onchange=async()=>{
 const file=el("audio-file").files[0];loadedFile=file;verified=false;el("audio-status").textContent="Verificando audio…";player.pause();player.removeAttribute("src");player.load();if(objectUrl)URL.revokeObjectURL(objectUrl);render();
 if(!file)return;
 try{
  if(file.size>100*1024*1024)throw Error("El editor admite hasta 100 MiB por pista.");
  if(!globalThis.crypto?.subtle)throw Error("El navegador no expone verificación SHA-256; abre desde localhost.");
  const hash=Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",await file.arrayBuffer())),v=>v.toString(16).padStart(2,"0")).join("");
  if(loadedFile!==file)return;if(hash!==audioHash)throw Error("El archivo no coincide con el maestro original.");
  objectUrl=URL.createObjectURL(file);player.src=objectUrl;verified=true;el("audio-status").textContent="Audio exacto verificado.";el("audio-status").className="ok";render();
 }catch(e){if(loadedFile!==file)return;el("audio-status").textContent=e.message;el("audio-status").className="error";}
};
player.onloadedmetadata=()=>{if(Math.abs(player.duration-duration)>.1){verified=false;player.pause();el("audio-status").textContent="Duración incompatible con la pista.";el("audio-status").className="error";render();}};
let animation=0;
function animate(){preview();if(!player.paused&&!player.ended)animation=requestAnimationFrame(animate);}
player.onplay=()=>{cancelAnimationFrame(animation);animate();};
player.onpause=()=>{cancelAnimationFrame(animation);preview();};
player.ontimeupdate=()=>{if(player.paused)preview();};
el("back").onclick=()=>{if(verified)player.currentTime=Math.max(0,player.currentTime-.1);};
el("forward").onclick=()=>{if(verified)player.currentTime=Math.min(duration,player.currentTime+.1);};
function seekEvent(direction){
 if(!verified||!events.length)return;
 const t=player.currentTime||0;
 const next=direction>0?events.find(x=>x>t+.025):events.slice().reverse().find(x=>x<t-.025);
 if(next!==undefined){player.currentTime=next;preview();}
}
if(el("acoustic-guide")){
 el("acoustic-prev").onclick=()=>seekEvent(-1);
 el("acoustic-next").onclick=()=>seekEvent(1);
}
el("mark-start").onclick=()=>setTime("start");el("mark-end").onclick=()=>setTime("end");
el("apply").onclick=apply;el("previous").onclick=()=>move(-1);el("next").onclick=()=>move(1);
el("clear").onclick=()=>{Object.assign(current(),{start:null,end:null,source:"unmarked"});delete current().confidence;delete current().phone_coverage;delete current().reason;draft.lines[selectedLine].reviewed=false;select(selectedLine,selectedWord);};
el("play-line").onclick=()=>{if(!verified)return;const line=draft.lines[selectedLine];const first=line.words.find(w=>finite(w.start));if(first)player.currentTime=Math.max(0,first.start-.3);player.play().catch(e=>status(e.message,true));};
el("review").onclick=()=>{if(!verified){status("Verifica el audio primero.",true);return;}try{checkReview(selectedLine);draft.lines[selectedLine].reviewed=true;status("Frase confirmada.");render();}catch(e){status(e.message,true);}};
el("save").onclick=()=>{const a=document.createElement("a"),url=URL.createObjectURL(new Blob([JSON.stringify(draft,null,2)],{type:"application/json"}));a.href=url;a.download="karaoke-draft.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
el("resume").onchange=async()=>{try{
 const file=el("resume").files[0];if(!file)return;if(file.size>2*1024*1024)throw Error("Borrador demasiado grande.");
 const d=JSON.parse(await file.text());
 if(d.schema!==1||d.kind!=="studio-karaoke-draft"||d.audio_sha256!==audioHash||d.lyrics_sha256!==original.lyrics_sha256||!Array.isArray(d.lines)||d.lines.length!==original.lines.length||d.lines.some((l,i)=>!Array.isArray(l.words)||l.words.length!==original.lines[i].words.length||l.words.some((w,j)=>w.text!==original.lines[i].words[j].text)))throw Error("El borrador no corresponde a esta letra/audio.");
 draft=d;draft.total_words=original.total_words;draft.audio_duration=duration;select(0,0);status("Borrador recuperado; revisa las frases y valida en Studio.");
 }catch(e){status(e.message,true);}};
document.addEventListener("keydown",e=>{if(e.ctrlKey||e.altKey||e.metaKey||["INPUT","BUTTON","TEXTAREA","AUDIO"].includes(e.target.tagName))return;const key=e.key.toLowerCase();if(key==="s"||key==="e"){e.preventDefault();setTime(key==="s"?"start":"end");}});
select(0,0);
