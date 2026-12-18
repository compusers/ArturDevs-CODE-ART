"use strict";
// Local, anonymous progress; no identity or academic certification.
window.STUDIO_STATE=data=>{
  const key=/^[a-f0-9]{64}$/.test(data.lesson_id||"")?"code-art:lesson:"+data.lesson_id:null;
  const max=data.questions.length;
  const lms=typeof window.STUDIO_LMS==="function"?window.STUDIO_LMS(data):null;
  const hosted=lms?.detected()===true;
  let storage=null;
  try{if(key&&!hosted){storage=window.localStorage;const test=key+":probe";storage.setItem(test,"1");storage.removeItem(test);}}catch(_){storage=null;}
  function validate(raw){
    if(!raw||raw.schema!==1||!Array.isArray(raw.completed)||raw.completed.length>max||
       !raw.completed.every(n=>Number.isInteger(n)&&n>=0&&n<max)||
       !Number.isFinite(raw.position)||raw.position<0||raw.position>(data.duration||0)+.1)return null;
    const completed=[...new Set(raw.completed)].sort((a,b)=>a-b);
    return {schema:1,position:raw.position,completed,finished:raw.finished===true&&completed.length===max};
  }
  function read(){
    try{return hosted?validate(lms.read()):storage?validate(JSON.parse(storage.getItem(key))):null;}catch(_){return null;}
  }
  function save(state){
    if(hosted){const item=validate({schema:1,...state});return item?lms.save(item):false;}
    if(!storage)return false;
    try{const item=validate({schema:1,...state});if(!item)return false;storage.setItem(key,JSON.stringify(item));return true;}
    catch(_){storage=null;return false;}
  }
  function clear(){if(hosted){lms.clear();return;}try{storage?.removeItem(key);}catch(_){storage=null;}}
  return {read,save,clear,available:()=>hosted?lms.active():!!storage,hosted,validate};
};
