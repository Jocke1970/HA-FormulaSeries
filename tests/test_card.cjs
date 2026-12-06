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
const attributes={matching:true,details:{Session:"Sprint Race"},last_frame:timestamp,received_at:{timing:timestamp,weather:timestamp},weather:{airtemp:25},results:{official:{label:"Official",rows},provisional:{label:"Provisional",rows},changes:[{name:"Driver 1",before:2,after:1}],standings:{note:"Test",drivers:[],teams:[]}}};
c.hass={states:{"sensor.test":{state:"Finalised",attributes}}};
let html=c.shadowRoot.innerHTML;
assert.match(html,/class="header tone-done"/);
assert.match(html,/formulaseries-header\.webp/);
assert.match(html,/Weather received/);
assert.ok(html.indexOf('class="podium-panel"')<html.indexOf('class="tablewrap"'));
assert.ok(html.indexOf('class="sidebar"')<html.indexOf("Post-race changes"));
assert.match(html,/<th>PTS<\/th>/);
assert.doesNotMatch(html,/\d+ s ago/);
c.hass={states:{"sensor.test":{state:"Started",attributes:{...attributes,track:{Message:"Clear"}}}}};
html=c.shadowRoot.innerHTML;
assert.match(html,/class="header tone-live"/);
assert.doesNotMatch(html,/<th>PTS<\/th>/);
assert.doesNotMatch(html,/class="podium-panel"/);
