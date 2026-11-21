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

  const names = ["decision_rules.py", "ranking.py", "day_plan.py"];
  const [python, sources] = await Promise.all([
    window.loadPyodide({indexURL: runtimeURL}),
    Promise.all(names.map(async (name) => {
      const response = await fetch(name);
      if (!response.ok) throw new Error("Could not load " + name);
      return response.text();
    })),
  ]);
  names.forEach((name, index) => python.FS.writeFile(name, sources[index]));
  python.runPython([
    "import json, sys",
    "sys.path.insert(0, '.')",
    "from day_plan import schedule",
    "def run_report(jules, river):",
    "    return json.dumps(schedule(jules, river))",
  ].join("\n"));
  return python.globals.get("run_report");
}

const el = id => document.getElementById(id);
let engine, plan, changes = new Map();
const time = minute => String(Math.floor(minute/60)).padStart(2,"0")+":"+String(minute%60).padStart(2,"0");
function review(only) {
  const mode = el("filter").value;
  const rows = plan.jobs.filter(j => only ? j.id===only : mode==="All jobs" || (mode==="Held jobs" ? !j.engineer : changes.has(j.id)));
  el("review").innerHTML = rows.map(j => '<div class="record"><b>'+j.id+'</b><span>'+j.task+' · '+j.site+'</span><span>'+time(j.start)+'–'+time(j.end)+'</span><span>'+(changes.get(j.id) || j.engineer || j.reason)+'</span></div>').join("") || "<p>No jobs in this view.</p>";
}
function draw() {
  const placed=plan.jobs.filter(j=>j.engineer);
  el("metrics").innerHTML=Object.entries({"SERVICE CALLS":plan.jobs.length,"PLACED":placed.length,"HELD":plan.jobs.length-placed.length,"TRAVEL MIN":placed.reduce((n,j)=>n+j.drive,0)}).map(([k,v])=>'<div><label>'+k+'</label><strong>'+v+'</strong></div>').join("");
  const times=[...new Set(plan.jobs.map(j=>j.start))];
  el("board").innerHTML='<div class="lane"><span>Crew</span>'+times.map(t=>'<span>'+time(t)+'</span>').join("")+'</div>'+plan.crew.map(name=>'<div class="lane"><b>'+name+'</b>'+times.map(t=>{
    const j=placed.find(x=>x.engineer===name&&x.start===t);
    return '<div class="slot">'+(j?'<button class="ticket '+j.skill+'" data-job="'+j.id+'">'+j.id+'<small>'+j.site+'</small></button>':'')+'</div>';
  }).join("")+'</div>').join(""); review();
}
async function run() {
  const inputs=[el("run"),el("jules"),el("river")]; inputs.forEach(x=>x.disabled=true);
  try {
    if (!engine) engine=await loadEngine();
    const next=JSON.parse(engine(el("jules").selectedIndex===1,el("river").selectedIndex===1));
    changes=new Map();
    if(plan) for(const j of next.jobs){const old=plan.jobs.find(x=>x.id===j.id);if(old.engineer!==j.engineer)changes.set(j.id,(old.engineer||"Held")+" → "+(j.engineer||"Held"));}
    el("filter").value=plan?"Changed jobs":"Held jobs";
    el("status").textContent=plan?changes.size+" assignments changed since the last run.":"Initial plan ready.";
    plan=next;draw();
  } catch(e){console.error(e);el("status").textContent="Could not run Python. Retry the plan.";}
  finally {inputs.forEach(x=>x.disabled=false);}
}
el("run").onclick=run;
el("filter").onchange=()=>plan&&review();
el("board").onclick=e=>{const job=e.target.closest("[data-job]");if(job){el("filter").value="All jobs";review();const row=[...el("review").children].find(r=>r.firstChild.textContent===job.dataset.job);row.scrollIntoView({block:"center"});row.style.background="#e0f1eb";}};
for (const id of ["river","jules"]) el(id).onchange=()=>el("status").textContent="Crew record changed. Rerun to apply.";
run();
