import fs from "node:fs";
import vm from "node:vm";
import assert from "node:assert/strict";
class El{
  constructor(){this.events={};this.children=[];this.hidden=true;this.currentTime=0;this.duration=5;this.paused=true;this.style={};this.clientWidth=640;this.clientHeight=360;this.videoWidth=640;this.videoHeight=360;}
  addEventListener(e,fn){(this.events[e]??=[]).push(fn);}
  dispatch(e){for(const fn of this.events[e]||[])fn();}
  append(x){this.children.push(x);}
  replaceChildren(){this.children=[];}
  querySelectorAll(){return this.children;}
  setAttribute(){} removeAttribute(){} focus(){}
  pause(){this.paused=true;this.dispatch("pause");}
  play(){this.paused=false;this.dispatch("play");return Promise.resolve();}
}
const ids=[...fs.readFileSync(new URL("../studio/web/lesson.html",import.meta.url),"utf8").matchAll(/id="([^"]+)"/g)].map(x=>x[1]);
const memory=new Map();const localStorage={setItem:(k,v)=>memory.set(k,v),getItem:k=>memory.get(k)??null,removeItem:k=>memory.delete(k)};
const data={title:"Prueba",lesson_id:"a".repeat(64),duration:5,video:"horizontal.mp4",captions:false,chapters:[],transcript:[],objectives:["Aprender"],
    hotspots:[{id:"a",start:.2,end:.9,title:"Detalle",description:"Explicación",x:.5,y:.4,jump:4}],
    questions:[{time:1,prompt:"Q1",options:["Mal","Bien"],correct:1,feedback:"Sí",remediation:.2,next:4},
      {time:2.5,prompt:"Q2",options:["Sí","No"],correct:0,feedback:"Correcto"}]};
function setup(){
  const nodes=Object.fromEntries(ids.map(id=>[id,new El()]));
  const ctx={window:{STUDIO_LESSON:data,localStorage},document:{getElementById:id=>nodes[id],createElement:()=>new El()}};
  for(const f of ["lesson-transcript.js","lesson-state.js","lesson-context.js","lesson.js"])vm.runInNewContext(fs.readFileSync(new URL("../studio/web/"+f,import.meta.url),"utf8"),ctx);
  return nodes;
}
let n=setup(),v=n.video;
v.currentTime=.4;v.dispatch("timeupdate");
assert.equal(n.hotspots.hidden,false);assert.equal(n["hotspot-layer"].children.length,1);
n["hotspot-buttons"].children[0].dispatch("click");assert.equal(n["hotspot-description"].textContent,"Explicación");
n["hotspot-jump"].dispatch("click");assert.equal(v.currentTime,1);assert.equal(n.quiz.hidden,false);
n.options.children[0].dispatch("click");assert.equal(n.remediation.hidden,false);
n.remediation.dispatch("click");assert.equal(v.currentTime,.2);assert.equal(n.quiz.hidden,true);
v.currentTime=1;v.dispatch("timeupdate");n.options.children[1].dispatch("click");
n.continue.dispatch("click");assert.equal(v.currentTime,2.5);assert.equal(n.quiz.hidden,false);assert.equal(n.prompt.textContent,"Q2");
n.options.children[0].dispatch("click");n.continue.dispatch("click");v.currentTime=5;v.dispatch("ended");
n=setup();assert.equal(n.resume.hidden,false);n.resume.dispatch("click");assert.equal(n.progress.value,2);assert.equal(n.video.currentTime,5);
n.reset.dispatch("click");assert.equal(n.progress.value,0);assert.equal(n.video.currentTime,0);
memory.set("code-art:lesson:"+data.lesson_id,JSON.stringify({schema:1,position:999,completed:[99],finished:true}));
n=setup();assert.equal(n.resume.hidden,true);
console.log("17 simulated checks passed: hotspots, guarded branching, remediation, resume, invalid storage");
