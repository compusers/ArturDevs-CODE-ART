// Minimal DOM harness for the actual generated script. Not a browser/layout/UX test.
import fs from "node:fs";
import vm from "node:vm";
import assert from "node:assert/strict";

const [file, outputFile] = process.argv.slice(2);
if (!file || !outputFile) throw Error("usage: node tests/menu_dom_smoke.mjs menu.html answers.json");
const html = fs.readFileSync(file, "utf8");
const planJson = html.match(/<script type="application\/json" id="plan">([\s\S]*?)<\/script>/)[1];
const script = html.match(/<script>\s*([\s\S]*?)<\/script>/);

class Element {
  constructor(tag) { this.tag=tag; this.children=[]; this.handlers={}; this.hidden=false; this.checked=false; this.textContent=""; }
  append(...nodes) { this.children.push(...nodes); }
  prepend(node) { this.children.unshift(node); }
  setAttribute(key,value) { this[key]=value; }
  get options() { return this.children; }
  get value() {return this._value ?? this.children.find(n=>n.selected)?.value ?? "";}
  set value(value) { this._value=String(value); }
  addEventListener(name,fn) {this.handlers[name]=fn;}
  fire(name,target=this) {return this.handlers[name]?.({target,preventDefault(){}});}
  querySelectorAll(selector) {
    const descendants=this.children.flatMap(n=>[n,...n.querySelectorAll("*")]);
    if(selector==="*")return descendants;
    return descendants.filter(n=>n.tag==="input"&&(selector!=="input:checked"||n.checked));
  }
  focus() {} select() {} click() { this.fire("click"); }
}
const root=new Element("main");
for (const id of ["fixed-section","fixed","form","groups","status","result","output","reset","copy","download","plan"]) {
  const n=new Element("div");n.id=id;root.append(n);
}
const document={createElement:tag=>new Element(tag),getElementById:id=>root.querySelectorAll("*").find(n=>n.id===id)};
const find=id=>document.getElementById(id);
find("plan").textContent=planJson;
let copied="";
const context={document,navigator:{clipboard:{writeText:async txt=>{copied=txt;}}},console,Blob,URL,setTimeout};
vm.runInNewContext(script[1],context,{timeout:1000});
const plan=JSON.parse(planJson);
assert(!find("field-watermark")&&!find("field-formats"),"explicit fields must stay fixed");
const set=(id,value)=>{const n=find("field-"+id);assert(n,id);n.value=value;find("form").fire("change",n);};
set("preset","identity");
assert.equal(find("field-character_count").value,"0");
assert.equal(find("field-narration").value,"none");
assert(find("field-voice").id);
set("preset","commercial");
assert.equal(find("field-presenters").value,"auto");
set("narration","female");
set("character_count",2);
set("characters","Arturo, Ahtziri");
set("presenters","Arturo");
set("mode","review");
find("form").fire("submit");
assert.equal(find("result").hidden,false);
const answers=JSON.parse(find("output").value);
assert.equal(answers.menu_id,plan.menu_id);
assert.equal(answers.answers.narration,"female");
assert.equal(answers.answers.character_count,2);
assert.equal(answers.answers.mode,"review");
assert(!("watermark" in answers.answers)&&!("formats" in answers.answers));
await find("copy").fire("click");
assert.equal(copied,find("output").value);
fs.writeFileSync(outputFile,JSON.stringify(answers,null,2));
console.log("Generated JS: preset changes, conditional fields, fixed fields, submit and copy PASS (DOM harness; not browser)");
