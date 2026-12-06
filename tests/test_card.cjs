const fs=require("node:fs"), vm=require("node:vm"), assert=require("node:assert/strict");
let C;
const ctx=vm.createContext({HTMLElement:class{attachShadow(){this.shadowRoot={innerHTML:"",addEventListener(){},querySelector(){return null;}};}},customElements:{get(){},define(_,c){C=c;}},window:{},Date});
vm.runInContext(fs.readFileSync("custom_components/formula_series/frontend/formula-series-card.js","utf8"),ctx);
const state=(...args)=>vm.runInContext("headerState("+args.map(x=>JSON.stringify(x)).join(",")+")",ctx);
for(const [args,tone] of [
[["Waiting",true,false,false,"Clear",false],"waiting"],
[["Inactive",false,false,false,"Clear",false],"waiting"],
[["Started",false,false,false,"Clear",false],"live"],
[["Started",false,false,false,"Safety Car",false],"yellow"],
[["Started",false,false,false,"VSC",false],"yellow"],
[["Suspended",false,false,false,"Red Flag",false],"red"],
[["Started",false,false,true,"Clear",false],"waiting"],
[["Finalised",false,true,false,"Red Flag",false],"done"]])assert.equal(state(...args).tone,tone);
const c=new C(); c.setConfig({entity:"sensor.test"});
const rows=[1,2,3].map(i=>({position:i,number:String(i),name:"Driver "+i,team:"Team",points:10-i,sectors:[]}));
const timestamp=new Date().toISOString();
const attributes={matching:true,details:{Session:"Sprint Race"},last_frame:timestamp,received_at:{timing:timestamp,weather:timestamp},weather:{airtemp:25},results:{official:{label:"Official",rows},provisional:{label:"Provisional",rows},changes:[{number:"1",name:"Driver 1",before:2,after:1,penalty_seconds:5,penalty_reason:"Track limits",document:"73"},{number:"2",name:"Driver 2",before:1,after:2},{number:"3",name:"Driver 3",before:3,after:"DSQ",document:"72"}],standings:{note:"Test",drivers:[{position:1,name:"Driver 1",change:1,points:242,added:19}],teams:[{position:2,name:"Team",change:-1,points:320,added:10}]}}};
c.sections.add("section:drivers");c.sections.add("section:teams");c.expanded.add("1");
c.hass={states:{"sensor.test":{state:"Finalised",attributes}}};
let html=c.shadowRoot.innerHTML;
assert.match(html,/class="header tone-done"/);
assert.match(html,/formulaseries-header\.webp/);
assert.match(html,/Weather received/);
assert.ok(html.indexOf('class="podium-panel"')<html.indexOf('class="tablewrap"'));
assert.ok(html.indexOf('class="sidebar"')<html.indexOf("Post-race changes"));
assert.match(html,/<th>PTS<\/th>/);
assert.doesNotMatch(html,/\d+ s ago/);
assert.match(html,/class="result-marker loss"[^>]*>\+5s PEN/);
assert.match(html,/class="result-marker gain official-move"[^>]*>↑ \+1 OFF<\/span><span class="result-marker loss"[^>]*>\+5s PEN/);
assert.match(html,/class="result-marker loss official-move"[^>]*>↓ −1 OFF/);
assert.match(html,/class="result-marker loss"[^>]*>DSQ/);
assert.match(html,/class="standing-delta gain"|class="num standing-delta gain"/);
assert.match(html,/class="num standing-delta loss"/);
assert.match(html,/<b>242<\/b>/);
assert.match(html,/<span class="points-change gain">\+19<\/span><b>242<\/b>/);
assert.match(html,/<span class="points-change gain">\+10<\/span><b>320<\/b>/);
assert.match(html,/class="points-change gain">\+19/);
assert.match(html,/Official correction/);
assert.match(html,/FIA doc 73/);
c.resultMode="provisional";c.render(true);
assert.doesNotMatch(c.shadowRoot.innerHTML,/class="result-marker (gain|loss)(?: official-move)?"/);
assert.doesNotMatch(c.shadowRoot.innerHTML,/Official correction/);
c.resultMode="official";
c.hass={states:{"sensor.test":{state:"Started",attributes:{...attributes,drivers:rows,track:{Message:"Clear"}}}}};
html=c.shadowRoot.innerHTML;
assert.match(html,/class="header tone-live"/);
assert.match(html,/<table class="table">/,"Live timing must render with driver data");
const timingTable=html.split('<table class="table">')[1].split("</table>")[0];
assert.doesNotMatch(timingTable,/<th>PTS<\/th>/);
assert.doesNotMatch(timingTable,/class="result-marker (gain|loss)(?: official-move)?"/);
assert.match(html,/<table class="standings">/);
assert.doesNotMatch(html,/class="podium-panel"/);
