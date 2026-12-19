import fs from "node:fs";
import vm from "node:vm";
import assert from "node:assert/strict";
const html=fs.readFileSync("studio/web/production-menu.html","utf8");
const ids=[...html.matchAll(/id="([^"]+)"/g)].map(x=>x[1]);
const nodes=Object.fromEntries(ids.map(id=>[id,{value:"",checked:false,hidden:false,style:{},classList:{toggle(){}},events:{},addEventListener(k,fn){this.events[k]=fn;},textContent:""}]));
const formats=["horizontal","vertical","square"].map(value=>({value,checked:false}));
const original={schema:1,profile:"music",formats:["horizontal","vertical"],clips:[{file:"clip.mp4",in:0,out:3}],audio:{mode:"master",file:"song.wav"},caption_mode:"karaoke",lyrics_alignment:{file:"alignment.json",reviewed:true}};
nodes.manifest.textContent=JSON.stringify(original);nodes["preview-format"].value="horizontal";
const body=html.match(/<script>\s*([\s\S]+?)<\/script>/)[1];
let saved;
const context=vm.createContext({document:{
 getElementById:id=>nodes[id],
 querySelectorAll:sel=>sel.includes(":checked")?formats.filter(f=>f.checked):formats,
 createElement:()=>({click(){}})
},Blob:class {constructor(a){saved=JSON.parse(a[0])}},URL:{createObjectURL:()=>"blob:mock",revokeObjectURL(){}},setTimeout:fn=>fn()});
vm.runInContext(body,context);
assert.equal(nodes.captions.value,"karaoke");assert.equal(nodes["mark-size"].value,"medium");
nodes.captions.value="off";nodes.watermark.checked=false;nodes.config.events.input();
assert.equal(nodes.alignment.hidden,true);assert.equal(nodes.sample.hidden,true);assert.equal(nodes.mark.hidden,true);
nodes.watermark.checked=true;nodes["mark-size"].value="large";nodes.position.value="top-left";
nodes["preview-format"].value="vertical";nodes.segment.value="5";nodes.config.events.input();
assert.match(nodes.frame.className,/vertical/);assert.equal(nodes.mark.style.left,"9%");
nodes.config.events.submit({preventDefault(){}});
assert.equal(saved.caption_mode,"off");assert.equal(saved.segment_seconds,5);assert.equal(saved.watermark_style.size,"large");
assert.deepEqual(saved.clips,original.clips);assert.deepEqual(saved.audio,original.audio);
nodes.captions.value="karaoke";nodes.reviewed.checked=false;nodes.config.events.submit({preventDefault(){}});
assert.match(nodes.status.textContent,/Revisa/);
assert.equal(nodes["academy-delivery"].hidden,true);
nodes.manifest.textContent=JSON.stringify({...original,profile:"academy",academy:{title:"Lección"},caption_mode:"off"});
const academyContext=vm.createContext(context.document?{document:context.document,Blob:context.Blob,URL:context.URL,setTimeout:context.setTimeout}:{});
vm.runInContext(body,academyContext);
assert.equal(nodes["academy-delivery"].hidden,false);
nodes["caption-delivery"].value="player";nodes.config.events.submit({preventDefault(){}});
assert.equal(saved.academy.caption_delivery,"player");
console.log(JSON.stringify({passed:true,checks:16,scope:"simulated DOM, no browser layout/interaction certification"}));
nodes.manifest.textContent=JSON.stringify({...original,formats:["horizontal"],caption_mode:"off",media_policy:{catalog:"assets-catalog.json",external:true,geo:true,native_orientation:true,purpose:"commercial",budget:"free"}});
vm.runInContext(body,vm.createContext({document:context.document,Blob:context.Blob,URL:context.URL,setTimeout:context.setTimeout}));
assert.equal(nodes["media-enabled"].disabled,true);
assert.equal(nodes["media-catalog"].value,"assets-catalog.json");
nodes["media-external"].checked=false;
nodes.config.events.submit({preventDefault(){}});
assert.deepEqual(saved.media_policy,{catalog:"assets-catalog.json",external:false,geo:true,native_orientation:true,purpose:"commercial",budget:"free"});
formats[1].checked=true;nodes.config.events.submit({preventDefault(){}});
assert.match(nodes.status.textContent,/independiente/);
console.log(JSON.stringify({passed:true,checks:4,scope:"media policy menu DOM simulation"}));
