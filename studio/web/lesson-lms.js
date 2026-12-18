"use strict";
// Optional SCORM 1.2 API adapter; the host LMS performs transport.
window.STUDIO_LMS=data=>{
  function find(start){
    let current=start;
    for(let i=0;i<10&&current;i++){
      try{if(current.API&&typeof current.API.LMSInitialize==="function")return current.API;
        if(current.parent===current)break;current=current.parent;}catch(_){break;}
    }
    return null;
  }
  let api=null,active=false,finished=false;
  try{api=find(window)||find(window.opener);active=!!api&&String(api.LMSInitialize(""))==="true";}catch(_){}
  function get(name){try{return api.LMSGetValue(name);}catch(_){return "";}}
  function set(name,value){try{return String(api.LMSSetValue(name,String(value)))==="true";}catch(_){return false;}}
  function read(){
    if(!active)return null;
    try{const state=JSON.parse(get("cmi.suspend_data"));return state.lesson_id===data.lesson_id?state.progress:null;}catch(_){return null;}
  }
  function save(progress){
    if(!active)return false;
    const serialized=JSON.stringify({lesson_id:data.lesson_id,progress});
    if(serialized.length>4000)return false;
    finished=progress.finished===true;
    const results=[set("cmi.suspend_data",serialized),set("cmi.core.lesson_location",progress.position.toFixed(2)),
      set("cmi.core.lesson_status",finished?"completed":"incomplete"),set("cmi.core.exit",finished?"":"suspend")];
    try{return results.every(Boolean)&&String(api.LMSCommit(""))==="true";}catch(_){return false;}
  }
  function clear(){if(active)save({schema:1,position:0,completed:[],finished:false});}
  if(active)window.addEventListener("pagehide",()=>{
    if(!active)return;
    try{set("cmi.core.exit",finished?"":"suspend");api.LMSCommit("");api.LMSFinish("");}catch(_){}active=false;
  });
  return {detected:()=>!!api,active:()=>active,read,save,clear};
};
