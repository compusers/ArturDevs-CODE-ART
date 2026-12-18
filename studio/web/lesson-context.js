"use strict";
// Contextual hotspots, with accessible textual alternatives.
window.STUDIO_CONTEXT=(data,video,seek)=>{
  const $=id=>document.getElementById(id), items=data.hotspots||[];
  const panel=$("hotspots"), buttons=$("hotspot-buttons"), detail=$("hotspot-detail"), markers=$("hotspot-layer");
  let activeKey="",selected=null;
  const button=(text,fn)=>{const b=document.createElement("button");b.textContent=text;b.addEventListener("click",fn);return b;};
  function open(item){
    selected=item.id;video.pause();
    $("hotspot-title").textContent=item.title;$("hotspot-description").textContent=item.description;
    const jump=$("hotspot-jump");jump.hidden=typeof item.jump!=="number";
    detail.hidden=false;$("hotspot-title").focus();
  }
  $("hotspot-close").addEventListener("click",()=>{detail.hidden=true;selected=null;buttons.querySelectorAll("button")[0]?.focus();});
  $("hotspot-jump").addEventListener("click",()=>{
    const item=items.find(x=>x.id===selected);if(!item||typeof item.jump!=="number")return;
    detail.hidden=true;selected=null;seek(item.jump);
  });
  function position(marker,item){
    const w=video.clientWidth,h=video.clientHeight,vw=video.videoWidth,vh=video.videoHeight;
    if(!w||!h||!vw||!vh){marker.hidden=true;return;}
    const scale=Math.min(w/vw,h/vh),dw=vw*scale,dh=vh*scale;
    marker.style.left=((w-dw)/2+dw*item.x)+"px";marker.style.top=((h-dh)/2+dh*item.y)+"px";
    marker.hidden=false;
  }
  let visual=[];
  function sync(){
    const active=items.filter(x=>x.start<=video.currentTime&&video.currentTime<x.end);
    const key=active.map(x=>x.id).join("\0");
    if(key===activeKey)return;
    activeKey=key;
    panel.hidden=!active.length;
    if(!active.some(x=>x.id===selected)){detail.hidden=true;selected=null;}
    buttons.replaceChildren();markers.replaceChildren();visual=[];
    active.forEach((item,i)=>{
      buttons.append(button(item.title,()=>open(item)));
      if(typeof item.x==="number"){
        const marker=button(String(i+1),()=>open(item));marker.className="hotspot-marker";
        marker.setAttribute("aria-hidden","true");marker.tabIndex=-1;markers.append(marker);
        visual.push([marker,item]);position(marker,item);
      }
    });
  }
  if(typeof window.ResizeObserver==="function")new window.ResizeObserver(()=>visual.forEach(([m,i])=>position(m,i))).observe(video);
  video.addEventListener("loadedmetadata",()=>visual.forEach(([m,i])=>position(m,i)));
  return sync;
};
