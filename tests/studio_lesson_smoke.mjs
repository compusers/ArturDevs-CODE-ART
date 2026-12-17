// DOM-level logic test only; browser rendering and actual playback remain separate.
import fs from "node:fs";
import vm from "node:vm";
import assert from "node:assert/strict";
class El {
  constructor(){this.events={};this.children=[];this.hidden=false;this.paused=true;this.currentTime=0;this.duration=4;this.textContent="";this.disabled=false;}
  addEventListener(e,fn){this.events[e]=fn;}
  dispatch(e){this.events[e]?.();}
  append(el){this.children.push(el);}
  replaceChildren(){this.children=[];}
  querySelectorAll(){return this.children;}
  focus(){}
  pause(){this.paused=true;}
  play(){this.paused=false;this.dispatch("play");return Promise.resolve();}
}
const ids=["video","title","quiz","prompt","feedback","continue","options","progress","count","chapters","status","reset"];
const elements=Object.fromEntries(ids.map(id=>[id,new El()]));
elements.quiz.hidden=true;
const data={title:"Lección",video:"horizontal.mp4",captions:false,chapters:[{time:0,title:"Inicio"},{time:2,title:"Aplicación"}],questions:[{time:1,prompt:"Pregunta",options:["A","B"],correct:1,feedback:"Correcto"}]};
const context={window:{STUDIO_LESSON:data},document:{getElementById:id=>elements[id],createElement:()=>new El()}};
vm.runInNewContext(fs.readFileSync(new URL("../studio/web/lesson.js",import.meta.url),"utf8"),context);
assert.equal(elements.title.textContent,"Lección");
assert.equal(elements.chapters.children.length,2);
elements.video.currentTime=2;elements.video.paused=false;elements.video.dispatch("timeupdate");
assert.equal(elements.quiz.hidden,false);
assert.equal(elements.video.paused,true);
assert.equal(elements.video.currentTime,1);
elements.options.children[0].dispatch("click");assert.match(elements.feedback.textContent,/Inténtalo/);
elements.options.children[1].dispatch("click");assert.equal(elements.progress.value,1);
elements.continue.dispatch("click");assert.equal(elements.quiz.hidden,true);assert.equal(elements.video.paused,false);
elements.reset.dispatch("click");assert.equal(elements.progress.value,0);assert.equal(elements.video.currentTime,0);
console.log("11 checks passed (simulated DOM only)");
