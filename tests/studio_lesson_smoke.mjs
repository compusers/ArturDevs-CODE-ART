// DOM-level logic test only; browser rendering and actual playback remain separate.
import fs from "node:fs";
import vm from "node:vm";
import assert from "node:assert/strict";
class El {
  constructor(){this.events={};this.children=[];this.hidden=false;this.paused=true;this.currentTime=0;this.duration=4;this.textContent="";this.disabled=false;this.attributes={};this.value="";this.style={};this.clientWidth=640;this.clientHeight=360;this.videoWidth=640;this.videoHeight=360;}
  addEventListener(e,fn){this.events[e]=fn;}
  dispatch(e){this.events[e]?.();}
  append(el){this.children.push(el);}
  replaceChildren(){this.children=[];}
  querySelectorAll(){return this.children;}
  setAttribute(k,v){this.attributes[k]=v;}
  removeAttribute(k){delete this.attributes[k];}
  focus(){}
  pause(){this.paused=true;}
  play(){this.paused=false;this.dispatch("play");return Promise.resolve();}
}
const ids=["video","title","quiz","prompt","feedback","continue","options","progress","count","chapters","status","reset","transcript-toggle","transcript","transcript-search","transcript-count","transcript-cues","hotspots","hotspot-buttons","hotspot-detail","hotspot-layer","hotspot-title","hotspot-description","hotspot-jump","hotspot-close","remediation","resume","objectives","objective-list","save-status","export-progress"];
const elements=Object.fromEntries(ids.map(id=>[id,new El()]));
elements.quiz.hidden=true;elements.transcript.hidden=true;
const data={title:"Lección",video:"horizontal.mp4",captions:true,transcript:[{start:0,end:.9,text:"Introducción al tema",words:[{time:0,end:.3,text:"Introducción"},{time:.3,end:.5,text:"al"},{time:.5,end:.9,text:"tema"}]},{start:2,end:3,text:"Aplicación práctica"}],chapters:[{time:0,title:"Inicio"},{time:2,title:"Aplicación"}],questions:[{time:1,prompt:"Pregunta",options:["A","B"],correct:1,feedback:"Correcto"}]};
const context={window:{STUDIO_LESSON:data},document:{getElementById:id=>elements[id],createElement:()=>new El()}};
vm.runInNewContext(fs.readFileSync(new URL("../studio/web/lesson-transcript.js",import.meta.url),"utf8"),context);
for(const f of ["lesson-state.js","lesson-context.js"])vm.runInNewContext(fs.readFileSync(new URL("../studio/web/"+f,import.meta.url),"utf8"),context);
vm.runInNewContext(fs.readFileSync(new URL("../studio/web/lesson.js",import.meta.url),"utf8"),context);
assert.equal(elements.title.textContent,"Lección");
assert.equal(elements.chapters.children.length,2);
elements["transcript-toggle"].dispatch("click");
assert.equal(elements.transcript.hidden,false);
const rows=elements["transcript-cues"].children;
assert.equal(rows.length,2);
elements.video.currentTime=.4;elements.video.dispatch("timeupdate");
assert.equal(rows[0].attributes["aria-current"],"true");
assert.equal(rows[0].children[1].children[1].className,"active-word");
elements["transcript-search"].value="aplicacion";elements["transcript-search"].dispatch("input");
assert.equal(rows[0].hidden,true);assert.equal(rows[1].hidden,false);
rows[1].dispatch("click");
assert.equal(elements.quiz.hidden,false);
assert.equal(elements.video.paused,true);
assert.equal(elements.video.currentTime,1);
elements.options.children[0].dispatch("click");assert.match(elements.feedback.textContent,/Inténtalo/);
elements.options.children[1].dispatch("click");assert.equal(elements.progress.value,1);
elements.continue.dispatch("click");assert.equal(elements.quiz.hidden,true);assert.equal(elements.video.paused,false);
elements.reset.dispatch("click");assert.equal(elements.progress.value,0);assert.equal(elements.video.currentTime,0);
elements["transcript-toggle"].dispatch("click");assert.equal(elements.transcript.hidden,true);
console.log("18 checks passed (simulated DOM only)");
