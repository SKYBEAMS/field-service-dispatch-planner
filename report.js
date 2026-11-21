const runtimeURL = "https://cdn.jsdelivr.net/pyodide/v0.27.7/full/";
const availability = document.getElementById("availability");
const button = document.getElementById("run");
const statusLine = document.getElementById("status");
let engine;
let hasPlan = false;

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

  const names = ["decision_rules.py", "ranking.py", "demo.py"];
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
    "from demo import inspection_plan",
    "def run_report(choice):",
    "    availability = {'yes': True, 'no': False, 'unknown': None}[choice]",
    "    return json.dumps(inspection_plan(availability))",
  ].join("\n"));
  return python.globals.get("run_report");
}

function showPlan(plan, choice) {
  const placed = plan.engineer !== null;
  document.getElementById("assigned").textContent = placed ? "1" : "0";
  document.getElementById("held").textContent = placed ? "0" : "1";
  document.getElementById("drive").textContent = plan.drive_minutes + " min";
  const tag = document.getElementById("tag");
  tag.textContent = placed ? "Assigned to " + plan.engineer : "Held";
  tag.classList.toggle("placed", placed);
  const specialist = {
    yes: "Jules is qualified, available and eighteen minutes away.",
    no: "Jules is qualified and unavailable.",
    unknown: "Jules is qualified and availability still needs confirmation.",
  };
  document.getElementById("reason").textContent =
    "River is four minutes away and lacks the inspection qualification. " + specialist[choice];
}

async function runPlan() {
  const choice = availability.value;
  button.disabled = true;
  availability.disabled = true;
  statusLine.textContent = "Running Python eligibility checks…";
  try {
    if (!engine) engine = await loadEngine();
    showPlan(JSON.parse(engine(choice)), choice);
    statusLine.textContent = hasPlan ? "Plan updated · Python checks complete."
      : "Initial plan · Change availability and rerun.";
    hasPlan = true;
    button.textContent = "Rerun plan";
  } catch (error) {
    if (engine) engine.destroy();
    engine = undefined;
    statusLine.textContent = "The plan could not run. Check your connection and retry.";
    button.textContent = "Retry plan";
    console.error(error);
  } finally {
    button.disabled = false;
    availability.disabled = false;
  }
}

availability.addEventListener("change", () => {
  statusLine.textContent = "Rerun the plan to apply this availability.";
});
document.getElementById("planner").addEventListener("submit", (event) => {
  event.preventDefault();
  if (!button.disabled) runPlan();
});
runPlan();
