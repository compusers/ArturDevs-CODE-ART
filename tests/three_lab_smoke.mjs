// Offline controls with a stub canvas. Run only against locally generated labs.
import fs from 'node:fs';
import vm from 'node:vm';
import assert from 'node:assert/strict';
const html=fs.readFileSync(process.argv[2],'utf8');
const elements={}, noop=()=>{};
let count=0, tick, clock=0;
const ctx={beginPath:noop,lineTo(x,y){assert(Number.isFinite(x+y));count++},
 closePath:noop,fill:noop,stroke:noop,clearRect:noop};
const sandbox={document:{querySelector(id){return elements[id]??={
 value:id==='#pitch'?50:0,add:noop,getContext:()=>ctx}}},
 Option:function(){},performance:{now:()=>clock},
 setInterval(fn){tick=fn;return 1},clearInterval:noop};
vm.runInNewContext(html.split('<script>')[1].split('</script>')[0],sandbox,{timeout:5000});
for(const [id,v] of [['#time',700],['#yaw',30],['#pitch',70],['select','room3']]){
 const before=count;
 elements[id].value=v;elements[id].oninput();assert(count>before);
}
elements['#reset'].onclick();
assert.equal(elements['#yaw'].value,0);
elements['#play'].onclick();clock=200;tick();
assert(elements['#time'].value>0);
console.log('PASS',count,'finite coordinates');
