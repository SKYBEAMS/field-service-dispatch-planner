const runtimeURL = "https://cdn.jsdelivr.net/pyodide/v0.27.7/full/";
async function loadEngine() {
  if (!window.loadPyodide) {
    await new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.src = runtimeURL + "pyodide.js";
      script.onload = resolve;
      script.onerror = () => {
        script.remove();
        reject(new Error("Could not load the Python runtime."));
      };
      document.head.append(script);
    });
  }

  const names = ["decision_rules.py", "day_plan.py"];
  const [python, sources] = await Promise.all([
    window.loadPyodide({indexURL: runtimeURL}),
    Promise.all(names.map(async (name) => {
      const response = await fetch(name + "?rules=3");
      if (!response.ok) throw new Error("Could not load " + name);
      return response.text();
    })),
  ]);
  names.forEach((name, index) => python.FS.writeFile(name, sources[index]));
  python.runPython([
    "import json, sys",
    "sys.path.insert(0, '.')",
    "from day_plan import schedule",
    "def run_report(jules, river, rules, snapshot):",
    "    return json.dumps(schedule(jules, river, json.loads(rules), json.loads(snapshot)))",
  ].join("\n"));
  return python.globals.get("run_report");
}

const el = id => document.getElementById(id);
const fields = ["assignment", "max_calls", "travel_limit", "shift_end", "tough_year"];
const key = "field-service-dispatch-planner.rules.v1";
let engine, plan, snapshot = null, locked = null, applied = null;
const time = n => String(Math.floor(n/60)).padStart(2,"0")+":"+String(n%60).padStart(2,"0");
function node(tag, text, cls) {
  const item = document.createElement(tag);
  item.textContent = text;
  if (cls) item.className = cls;
  return item;
}
const crew = ["Morgan", "Avery", "Sam", "River", "Jules", "Ellis"];
const hints = {
  nearest: "Assign each booking to the closest eligible technician.",
  balanced: "Give each booking to the eligible technician with the fewest calls.",
  coverage: "Compare whole-day plans by calls placed, then balance crew workloads.",
  fuel: "Keep the highest coverage found, then minimize estimated drive minutes."
};
for (const name of crew) {
  const label = node("label", "");
  const input = document.createElement("input");
  input.type = "checkbox";
  input.value = name;
  label.append(input, node("span", name));
  el("exceptions").append(label);
}
const boxes = [...el("exceptions").querySelectorAll("input")];
function rules() {
  const values = Object.fromEntries(fields.map(k => [k, k === "assignment" ? el(k).value : Number(el(k).value)]));
  values.exceptions = boxes.filter(box => box.checked).map(box => box.value);
  return values;
}
const factory = rules();
function valid(config) {
  return fields.every(k => [...el(k).options].some(o => o.value === String(config[k])))
    && Array.isArray(config.exceptions) && config.exceptions.every(name => crew.includes(name));
}
try {
  const saved = JSON.parse(localStorage.getItem(key));
  if (saved) {
    const migrated = {...factory, ...saved};
    if (valid(migrated)) locked = migrated;
  }
} catch {}
function setRules(config) {
  for (const k of fields) el(k).value = config[k];
  for (const box of boxes) box.checked = config.exceptions.includes(box.value);
}
function syncLock() {
  el("goalHint").textContent=hints[el("assignment").value];
  el("unlock").hidden=!locked;
  el("lock").disabled=!applied || JSON.stringify(applied)!==JSON.stringify(rules());
  el("saved").textContent=locked?"Saved defaults apply to each new day in this browser.":"Save the rules after a successful run to reuse them in this browser.";
}
function draw() {
  const placed=plan.jobs.filter(j=>j.engineer), held=plan.jobs.filter(j=>!j.engineer);
  el("day").textContent=plan.date+(snapshot?" · Imported snapshot":" · Fictional service day");
  el("activePolicy").textContent=el("assignment").selectedOptions[0].textContent;
  for (const box of boxes) box.nextSibling.textContent=box.value+" · Y"+plan.years[box.value];
  const metrics=el("metrics"); metrics.replaceChildren();
  for(const [title,n] of Object.entries({"SERVICE CALLS":plan.jobs.length,"PLACED":placed.length,"HELD":held.length,"EST. DRIVE MIN":placed.reduce((v,j)=>v+j.drive,0)})){
    const item=node("div",""); item.append(node("label",title),node("strong",n));metrics.append(item);
  }
  const slots=[...new Set(plan.jobs.map(j=>j.start))], board=el("board");
  board.style.setProperty("--slots",Math.max(1,slots.length));board.replaceChildren();
  const head=node("div","","lane");head.append(node("span","Crew"),...slots.map(t=>node("span",time(t))));board.append(head);
  for(const name of plan.crew){
    const lane=node("div","","lane");const tech=node("b",name);tech.append(node("small","Year "+plan.years[name]));lane.append(tech);
    for(const start of slots){
      const cell=node("div","","slot"), j=placed.find(j=>j.engineer===name&&j.start===start);
      if(j){
        const ticket=node("button",j.id,"ticket "+j.skill);ticket.append(node("small",j.site));
        if (j.tough) ticket.append(node("em",j.exception_used?"Approved exception":"Tough job"));
        ticket.onclick=()=>{el("jobTitle").textContent=j.task;el("jobInfo").textContent=[j.id,j.site,name,time(j.start)+"–"+time(j.end),j.drive+" min drive", ...(j.tough?[j.exception_used?"Named experience exception used":"Tough-job experience met"]:[])].join(" · ");el("job").showModal();};
        cell.append(ticket);
      }
      lane.append(cell);
    }
    board.append(lane);
  }
  el("remaining").textContent=held.length+" remaining";
  el("review").replaceChildren(...held.map(j=>{
    const row=node("div","","record");row.append(node("b",j.id),node("span",j.task+" · "+j.site+(j.tough?" · Tough job":"")),node("span",time(j.start)+"–"+time(j.end)),node("span",j.reason));return row;
  }));
  if(!held.length)el("review").append(node("p","Queue clear. No jobs are on hold."));
}
const controls=[...document.querySelectorAll("aside select, aside input, aside button, .snapshot input, .snapshot button")];
async function run(incoming) {
  const importing=incoming!==undefined;
  const config=importing?(locked||factory):rules();
  controls.forEach(x=>x.disabled=true);
  try {
    if(!engine)engine=await loadEngine();
    const next=JSON.parse(engine(importing?incoming.jules:el("jules").selectedIndex===1,
      importing?incoming.river:el("river").selectedIndex===1,JSON.stringify(config),JSON.stringify(importing?incoming:snapshot)));
    if(importing){
      snapshot=incoming;setRules(config);el("jules").selectedIndex=Number(incoming.jules);el("river").selectedIndex=Number(incoming.river);
    }
    plan=next;applied=config;draw();el("status").textContent="Plan ready.";
  } finally {controls.forEach(x=>x.disabled=false);syncLock();}
}
el("lock").onclick=()=>{try{localStorage.setItem(key,JSON.stringify(applied));locked=applied;syncLock();}catch{el("saved").textContent="This browser could not save defaults.";}};
el("unlock").onclick=()=>{try{localStorage.removeItem(key);locked=null;syncLock();}catch{el("saved").textContent="Could not clear defaults.";}};
for(const input of [...fields.map(el),el("river"),el("jules"),...boxes])input.onchange=()=>{syncLock();el("status").textContent="Rerun to apply your edits.";};
const rerun=()=>run().catch(()=>{el("status").textContent="Could not run Python. Retry the plan.";});
el("run").onclick=rerun;
async function loadSnapshot(read) {
  try{
    const data=JSON.parse(await read());
    if(!data || typeof data.jules!=="boolean" || typeof data.river!=="boolean")throw Error();
    await run(data); el("fileStatus").textContent="Snapshot loaded.";
  }catch{el("fileStatus").textContent="Could not load this snapshot. Check the example format.";}
}
el("example").onclick=()=>loadSnapshot(async()=>{const res=await fetch("example-snapshot.json");if(!res.ok)throw Error();return res.text();});
el("file").onchange=()=>{const file=el("file").files[0];el("file").value="";if(file)loadSnapshot(()=>{if(file.size>500000)throw Error();return file.text();});};
setRules(locked||factory);syncLock();rerun();
