import fs from "node:fs";
import vm from "node:vm";
import assert from "node:assert/strict";
const data={lesson_id:"a".repeat(64),duration:5,questions:[{},{}]};
const fields=new Map();let commits=0,finishes=0,localReads=0;
const events={};
const API={LMSInitialize:()=>"true",LMSGetValue:k=>fields.get(k)||"",LMSSetValue(k,v){fields.set(k,v);return "true";},
  LMSCommit(){commits++;return "true";},LMSFinish(){finishes++;return "true";}};
function setup(api){
  const window={API:api,addEventListener(e,f){events[e]=f;},get localStorage(){localReads++;throw Error("should not access local storage in LMS");}};window.parent=window;
  const context={window};
  for(const f of ["lesson-lms.js","lesson-state.js"])vm.runInNewContext(fs.readFileSync(new URL("../studio/web/"+f,import.meta.url),"utf8"),context);
  return window.STUDIO_STATE(data);
}
let store=setup(API);assert.equal(store.hosted,true);assert.equal(store.available(),true);
assert.equal(store.save({position:2,completed:[0],finished:false}),true);
assert.equal(fields.get("cmi.core.lesson_status"),"incomplete");
assert.equal(fields.get("cmi.core.exit"),"suspend");
assert.equal(store.read().position,2);
assert.equal(store.save({position:5,completed:[0,1],finished:true}),true);
assert.equal(fields.get("cmi.core.lesson_status"),"completed");
assert.equal(fields.has("cmi.core.score.raw"),false);
assert.equal(commits,2);
events.pagehide();assert.equal(finishes,1);
store=setup({...API,LMSInitialize:()=>"false"});assert.equal(store.hosted,true);assert.equal(store.available(),false);
assert.equal(store.save({position:2,completed:[0],finished:false}),false);assert.equal(localReads,0);
console.log("14 simulated SCORM API checks; real LMS pending");
