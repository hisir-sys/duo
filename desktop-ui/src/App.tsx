import { useEffect, useMemo, useState } from "react";
import { Button } from "@astryxdesign/core/Button";
import { Activity, Bell, BookOpen, Check, ChevronDown, Code2, FolderKanban, GitPullRequest, LayoutDashboard, Moon, Search, Settings2, ShieldCheck, Sun, Users, Workflow, Bot, BrainCircuit, FlaskConical, Sparkles, ArrowUpRight, CircleDot, GitBranch, Radio, ListChecks, FileCode2, FileText, Folder, ChevronRight, Plus, Play, Terminal, CircleCheck, CircleDashed, AlertTriangle, MessageSquare, FileDiff, GitCommit, KeyRound, RefreshCw, LoaderCircle, LockKeyhole } from "lucide-react";


const updates = [
  ["OR", "Orchestrator prepared a project plan", "Website refresh · 8 minutes ago", "Planning"],
  ["RV", "Review is waiting for your approval", "API integration · 24 minutes ago", "Review"],
  ["CD", "Coding worker completed a proposal", "Desktop UI · 1 hour ago", "Completed"],
  ["RS", "Research notes were added", "Provider comparison · 2 hours ago", "Research"]
];

const agents = [
  { id: "orchestrator", name: "Master Orchestrator", short: "Orchestrator", role: "Planning & coordination", type: "Coordination", icon: BrainCircuit, color: "blue", description: "Coordinates the work. It reads project context, breaks requests into tasks, and routes work to the right specialist.", responsibilities: ["Understand the request and project context", "Create a structured execution plan", "Assign work to specialist agents", "Collect results for a final response"], tools: ["Project context", "Task planning", "Worker routing"], model: "Configured by backend", state: "Role profile" },
  { id: "coding", name: "Coding Agent", short: "Coding", role: "Implementation", type: "Build", icon: Code2, color: "slate", description: "Works on implementation tasks in an isolated workspace, keeping proposed changes separate until they are ready to review.", responsibilities: ["Inspect relevant source files", "Implement approved code changes", "Keep changes scoped to the task", "Summarise files changed"], tools: ["Repository workspace", "Code editing", "Change summary"], model: "Configured by backend", state: "Role profile" },
  { id: "testing", name: "Testing Agent", short: "Testing", role: "Quality assurance", type: "Quality", icon: FlaskConical, color: "green", description: "Checks proposed work with the project's available tests and reports failures or areas that still need attention.", responsibilities: ["Identify relevant tests", "Run available checks", "Report failures clearly", "Summarise verification limits"], tools: ["Test runner", "Validation reports", "Issue summaries"], model: "Configured by backend", state: "Role profile" },
  { id: "review", name: "Review Agent", short: "Review", role: "Code review & safety", type: "Quality", icon: ShieldCheck, color: "amber", description: "Reviews proposed changes for correctness, scope, maintainability, and potential regressions before they are accepted.", responsibilities: ["Review the change set", "Look for regressions and edge cases", "Check scope and project conventions", "Return actionable findings"], tools: ["Diff inspection", "Review checklist", "Finding reports"], model: "Configured by backend", state: "Role profile" },
  { id: "research", name: "Research Agent", short: "Research", role: "Technical research", type: "Research", icon: BookOpen, color: "violet", description: "Gathers and organises technical information to support decisions, comparisons, and implementation plans.", responsibilities: ["Investigate a technical question", "Compare suitable approaches", "Record sources and trade-offs", "Deliver a concise research brief"], tools: ["Research workspace", "Source notes", "Comparison briefs"], model: "Configured by backend", state: "Role profile" }
];

function AgentsScreen({ query }: { query: string }) {
  const [filter, setFilter] = useState("All profiles");
  const [selectedId, setSelectedId] = useState("orchestrator");
  const [backendHealth,setBackendHealth] = useState<any>(null);
  const [liveRuns,setLiveRuns] = useState<any[]>([]);
  useEffect(()=>{Promise.all([window.duoDesktop.backend.invoke("health"),window.duoDesktop.backend.invoke("runs.list_all")]).then(([health,runData])=>{setBackendHealth(health);setLiveRuns(runData.runs||[]);}).catch(()=>setBackendHealth(null));},[]);
  const filters = ["All profiles", "Coordination", "Build", "Quality", "Research"];
  const visibleAgents = useMemo(() => agents.filter(agent => {
    const matchesFilter = filter === "All profiles" || agent.type === filter;
    const matchesQuery = [agent.name, agent.role, agent.type, agent.description].join(" ").toLowerCase().includes(query.toLowerCase());
    return matchesFilter && matchesQuery;
  }), [filter, query]);
  const selected = agents.find(agent => agent.id === selectedId) ?? agents[0];
  const SelectedIcon = selected.icon;
  return <div className="content agent-content">
    <section className="welcome agent-welcome"><div><label>— YOUR TEAM</label><h1>Meet your agents.</h1><p>Specialist roles, coordinated by one central orchestrator.</p></div><span className="preview">● PYTHON WORKER ROLES</span></section>
    <section className="agent-summary">
      <article><span className="summary-icon"><Users size={17}/></span><div><strong>05</strong><small>Agent profiles</small></div></article>
      <article><span className="summary-icon"><BrainCircuit size={17}/></span><div><strong>01</strong><small>Orchestrator</small></div></article>
      <article><span className="summary-icon"><Bot size={17}/></span><div><strong>04</strong><small>Worker roles</small></div></article>
      <div className={"connection-note " + (backendHealth?.ok ? "connected" : "")}><CircleDot size={14}/><span>{backendHealth === null ? "Checking Python core" : backendHealth?.ok ? "Python core connected" : "Python core unavailable"}</span></div>
    </section>
    <div className="agent-layout">
      <section className="agent-list-panel">
        <div className="agent-list-head"><div><label>AGENT DIRECTORY</label><h2>All profiles <span>{visibleAgents.length}</span></h2></div><span className="profile-note">{backendHealth?.ok?"Connected to local Python core":"Checking backend connection"}</span></div>
        <div className="agent-filters" role="group" aria-label="Filter agents">
          {filters.map(item => <button key={item} className={filter === item ? "selected" : ""} onClick={() => setFilter(item)}>{item}</button>)}
        </div>
        <div className="agent-cards">
          {visibleAgents.map(agent => {
            const Icon = agent.icon;
            return <button key={agent.id} className={selectedId === agent.id ? "agent-card selected" : "agent-card"} onClick={() => setSelectedId(agent.id)} aria-pressed={selectedId === agent.id}>
              <span className={"agent-avatar " + agent.color}><Icon size={19}/></span>
              <span className="agent-card-copy"><strong>{agent.name}</strong><small>{agent.role}</small><em><i/>{agent.state}</em></span>
              <ArrowUpRight size={16} className="agent-open"/>
            </button>;
          })}
          {!visibleAgents.length && <div className="agent-empty">No agent profiles match this search.</div>}
        </div>
      </section>
      <aside className="agent-detail">
        <div className="detail-top"><span>PROFILE DETAILS</span><span className="detail-preview">PREVIEW</span></div>
        <div className={"detail-avatar " + selected.color}><SelectedIcon size={25}/></div>
        <h2>{selected.name}</h2><p className="detail-role">{selected.role}</p>
        <div className="detail-state"><span><CircleDot size={13}/>{selected.state}</span><small>{backendHealth === null ? "Checking local backend…" : backendHealth?.ok ? "Role profile · execution is managed in Master Control Room" : "Local backend is unavailable · reconnect to enable execution"}</small></div>
        <p className="detail-description">{selected.description}</p>
        <div className="detail-section"><h3>Responsibilities</h3>{selected.responsibilities.map(item => <div className="detail-line" key={item}><Check size={14}/><span>{item}</span></div>)}</div>
        <div className="detail-section"><h3>Capability areas</h3><div className="capability-tags">{selected.tools.map(item => <span key={item}>{item}</span>)}</div></div>
        <div className="detail-model"><span>MODEL CONFIGURATION</span><strong>{selected.model}</strong><small>Actual provider and model are managed by the existing backend.</small></div>
      </aside>
    </div>
    <section className="agent-flow-note"><span><Workflow size={17}/></span><div><strong>One coordinator. Four specialists.</strong><p>The Orchestrator plans and delegates; worker profiles describe the specialist roles. Live execution, logs, and configuration will appear after the gradual backend connection is implemented.</p></div></section>
    <footer className="page-foot"><span>DuoAI Studio · Worker directory</span><span>{liveRuns.length} persisted worker runs · Python core {backendHealth?.ok?"connected":"not connected"}</span></footer>
  </div>;
}
const controlNodes = [
  { id: "orchestrator", name: "Master Orchestrator", role: "Plans and coordinates work", type: "Coordinator", icon: BrainCircuit, color: "blue", description: "The central coordinator reads the request and project context, creates a plan, and routes suitable tasks to specialist workers.", inputs: ["User request", "Project context"], outputs: ["Execution plan", "Assigned tasks"], stage: "Central coordinator" },
  { id: "coding", name: "Coding Agent", role: "Implements approved tasks", type: "Worker", icon: Code2, color: "slate", description: "Handles implementation in an isolated workspace and returns a proposed change set with a clear summary.", inputs: ["Assigned task", "Relevant source files"], outputs: ["Proposed code changes", "Change summary"], stage: "Specialist worker" },
  { id: "testing", name: "Testing Agent", role: "Runs relevant checks", type: "Worker", icon: FlaskConical, color: "green", description: "Runs available project checks against proposed work and reports what passed, failed, or could not be verified.", inputs: ["Proposed changes", "Project test setup"], outputs: ["Test results", "Failure details"], stage: "Specialist worker" },
  { id: "review", name: "Review Agent", role: "Inspects quality and scope", type: "Worker", icon: ShieldCheck, color: "amber", description: "Inspects the proposed change set for correctness, regressions, maintainability, and alignment with the requested scope.", inputs: ["Proposed changes", "Task requirements"], outputs: ["Review findings", "Approval recommendation"], stage: "Specialist worker" },
  { id: "research", name: "Research Agent", role: "Finds technical context", type: "Worker", icon: BookOpen, color: "violet", description: "Collects technical information and compares options to help the coordinator make informed implementation decisions.", inputs: ["Research question", "Project constraints"], outputs: ["Research notes", "Option comparison"], stage: "Specialist worker" }
];

function MasterControlRoom({ query }: { query:string }) {
  const [goal,setGoal]=useState("");
  const [projectRoot,setProjectRoot]=useState("");
  const [projects,setProjects]=useState<any[]>([]);
  const [savedRuns,setSavedRuns]=useState<any[]>([]);
  const [projectId,setProjectId]=useState("adhoc");
  const [plan,setPlan]=useState<any>(null);
  const [run,setRun]=useState<any>(null);
  const [busy,setBusy]=useState<"plan"|"run"|"">("");
  const [error,setError]=useState("");
  const [status,setStatus]=useState("");
  const [projectContext,setProjectContext]=useState("");
  const [testOutput,setTestOutput]=useState<any>(null);
  const [testBusy,setTestBusy]=useState(false);
  const [appliedTaskId,setAppliedTaskId]=useState("");
  const makePlan=async()=>{
    setBusy("plan");setError("");setStatus("Asking the configured Master provider to plan this work…");setRun(null);
    try{const data=await window.duoDesktop.backend.invoke("master.plan",{goal,project_root:projectRoot.trim()||undefined});setPlan(data.plan);setProjectContext(data.project_context||"");if(data.project_root)setProjectRoot(data.project_root);setStatus("Plan created with bounded, read-only project context.");}
    catch(e){setError((e as Error).message);setStatus("");}finally{setBusy("");}
  };
  const restoreSavedRun=(runId:string)=>{const saved=savedRuns.find(item=>item.run_id===runId);if(saved){setRun(saved);setProjectId(saved.project_id||"adhoc");setStatus("Restored saved run "+saved.run_id.slice(0,8)+". Choose the target folder to inspect or apply its proposals.");setError("");}};
  const runWorkers=async()=>{
    if(!plan)return;
    setBusy("run");setError("");setStatus("Running isolated worker agents. This may take a few minutes…");
    try{const data=await window.duoDesktop.backend.invoke("master.run",{plan,project_id:projectId,project_context:projectContext});setRun(data.run);setStatus("Worker run finished. Proposed files remain isolated for review.");}
    catch(e){setError((e as Error).message);setStatus("");}finally{setBusy("");}
  };
  const applyProposal=async(taskId:string)=>{if(!run||!projectRoot.trim())return;if(!window.confirm("Apply this proposal to the selected folder? Existing files will be backed up."))return;setBusy("run");setError("");try{const result=await window.duoDesktop.backend.invoke("proposals.apply",{run_id:run.run_id,task_id:taskId,project_root:projectRoot.trim()});setAppliedTaskId(taskId);setStatus("Applied "+result.applied.length+" file(s). Backups: "+result.backup_folder);}catch(e){setError((e as Error).message);}finally{setBusy("");}};
  const rollbackProposal=async(taskId:string)=>{if(!run||!projectRoot.trim())return;if(!window.confirm("Restore the original files from the saved backups?"))return;setBusy("run");setError("");try{const result=await window.duoDesktop.backend.invoke("proposals.rollback",{run_id:run.run_id,task_id:taskId,project_root:projectRoot.trim()});setAppliedTaskId("");setStatus("Rolled back "+result.rolled_back.length+" file(s).");}catch(e){setError((e as Error).message);}finally{setBusy("");}};
  const chooseProjectFolder=async()=>{try{const selected=await window.duoDesktop.chooseProjectFolder();if(selected)setProjectRoot(selected);}catch(e){setError((e as Error).message);}};
  const runChecks=async(command:string)=>{if(!projectRoot.trim()){setError("Enter a project folder first.");return;}if(!window.confirm("Run this test/build command in the selected project? Its configured local test/build scripts will execute."))return;setTestBusy(true);setTestOutput(null);setError("");try{setTestOutput(await window.duoDesktop.backend.invoke("tests.run",{project_root:projectRoot.trim(),command}));}catch(e){setError((e as Error).message);}finally{setTestBusy(false);}};
  const visible=controlNodes.filter(node=>[node.name,node.role,node.description,node.type].join(" ").toLowerCase().includes(query.toLowerCase()));
  const stages=plan?.stages??[];
  useEffect(()=>{Promise.all([window.duoDesktop.backend.invoke("projects.list"),window.duoDesktop.backend.invoke("runs.list_all")]).then(([projectData,runData])=>{setProjects(projectData.projects||[]);setSavedRuns(runData.runs||[]);}).catch(e=>setError((e as Error).message));},[]);
  return <div className="content control-content">
    <section className="welcome control-welcome"><div><label>— MASTER ORCHESTRATION</label><h1>Master Control Room.</h1><p>Plan work with the Python Master Orchestrator, then delegate approved tasks to isolated specialist workers.</p></div><span className="preview">● LIVE BACKEND OPERATIONS</span></section>
    <section className="master-console">
      <div className="master-console-head"><div><span className="section-kicker">01 — NEW EXECUTION</span><h2>What should Duo work on?</h2><p>The Master creates a dependency-aware plan using your configured providers.</p></div><span className="master-console-mark"><BrainCircuit size={21}/></span></div>
      <textarea value={goal} onChange={e=>setGoal(e.target.value)} placeholder="Describe the goal, constraints, expected result, and any important context…" rows={4}/>
      <label className="master-path-label">SAVE RUN UNDER PROJECT</label><select className="master-project-select" value={projectId} onChange={e=>setProjectId(e.target.value)}><option value="adhoc">Ad hoc run · no project</option>{projects.map(project=><option key={project.id} value={project.id}>{project.name}</option>)}</select>
      <label className="master-path-label">REOPEN A SAVED RUN <span>PERSISTED LOCALLY</span></label><select className="master-project-select" value={run?.run_id||""} onChange={e=>restoreSavedRun(e.target.value)}><option value="">Choose a previous run…</option>{savedRuns.map(item=><option key={item.run_id} value={item.run_id}>{item.run_id.slice(0,8)} · {item.status} · {item.completed||0} completed</option>)}</select>
      <label className="master-path-label">OPTIONAL PROJECT FOLDER <span>READ-ONLY CONTEXT INSPECTION</span></label>
      <input className="master-path-input" value={projectRoot} onChange={e=>setProjectRoot(e.target.value)} placeholder="e.g. /home/user/Projects/my-app"/><button type="button" className="master-path-browse" onClick={chooseProjectFolder}>Browse folders…</button>
      <div className="master-console-actions"><small><LockKeyhole size={13}/> Provider keys stay in the OS credential vault</small><button onClick={makePlan} disabled={!!busy||!goal.trim()}>{busy==="plan"?<LoaderCircle size={15} className="spin"/>:<Sparkles size={15}/>} Create plan</button></div>
      {status&&<p className="master-status"><CircleDot size={13}/>{status}</p>}
      {error&&<p className="master-error">{error}</p>}
    </section>
    {plan&&<section className="master-plan-panel">
      <header className="editorial-panel-head"><div><span className="section-kicker">02 — VALIDATED PLAN</span><h2>Execution plan</h2><p>{plan.tasks.length} tasks · {stages.length} dependency stages · Master: {plan.master_provider}</p></div><button onClick={runWorkers} disabled={!!busy}>{busy==="run"?<LoaderCircle size={14} className="spin"/>:<Play size={14}/>} Run workers</button></header>
      <div className="master-stage-list">{stages.map((stage:string[],index:number)=><div className="master-stage" key={index}><span className="master-stage-label">STAGE {String(index+1).padStart(2,"0")}</span><div>{stage.map((id:string)=>{const task=plan.tasks.find((item:any)=>item.id===id);return task?<article className="master-task-card" key={id}><div><span className={"master-role-icon "+task.role}>{task.role==="coding"?<Code2 size={15}/>:task.role==="testing"?<FlaskConical size={15}/>:task.role==="review"?<ShieldCheck size={15}/>:<BookOpen size={15}/>}</span><span><b>{task.title}</b><small>{task.role} · {task.provider}</small></span></div><p>{task.instructions}</p><small className="master-criteria">ACCEPTANCE · {task.acceptance_criteria.join(" · ")}</small></article>:null;})}</div></div>)}</div>
      <p className="master-safety-note"><ShieldCheck size={14}/> Worker agents produce proposed files in isolated workspaces. They do not run commands or modify your selected source project.</p>
    </section>}
    {run&&<section className="master-run-panel"><header><div><span className="section-kicker">03 — WORKER RESULTS</span><h2>Run complete</h2></div><span className="master-run-id">{run.run_id.slice(0,8)}</span></header><div className="master-run-metrics"><article><b>{run.completed}</b><small>Completed</small></article><article><b>{run.failed}</b><small>Failed</small></article><article><b>{run.blocked}</b><small>Blocked</small></article></div>{run.results.map((item:any)=><article className="master-result" key={item.task_id}><div><b>{item.task_id}</b><span className={"master-result-status "+item.status}>{item.status}</span></div><small>{item.role} · {item.provider}</small>{item.error&&<p>{item.error}</p>}{item.artifacts?.length>0&&<><p>Proposed files: {item.artifacts.join(", ")}</p>{projectRoot.trim()&&(appliedTaskId===item.task_id?<button onClick={()=>rollbackProposal(item.task_id)} disabled={!!busy}>Roll back applied files</button>:<button onClick={()=>applyProposal(item.task_id)} disabled={!!busy}>Review & apply proposal</button>)}</>}<details><summary>View worker output</summary><pre>{item.output||item.error||"No output."}</pre></details></article>)}<div className="master-console-actions"><button onClick={()=>runChecks("pytest")} disabled={testBusy||!projectRoot.trim()}>Run Python tests</button><button onClick={()=>runChecks("npm-build")} disabled={testBusy||!projectRoot.trim()}>Run npm build</button></div>{testOutput&&<article className="master-result"><b>{testOutput.command} · {testOutput.passed?"passed":"failed"}</b><pre>{testOutput.output||"No output."}</pre></article>}<p className="master-safety-note"><ShieldCheck size={14}/> Workers never run shell commands. Tests are explicit user actions, fixed commands, 180-second timeout. Applying proposals requires confirmation and preserves backups.</p></section>}
    <section className="control-layout">
      <section className="control-map-panel"><div className="control-panel-head"><div><label>WORKER DIRECTORY</label><h2>Specialist roles</h2></div><span className="map-legend"><i/> Python worker system</span></div><div className="workflow-workers master-workers">{visible.filter(node=>node.id!=="orchestrator").map(node=>{const Icon=node.icon;return <article className="workflow-node worker" key={node.id}><span className={"workflow-node-icon "+node.color}><Icon size={18}/></span><span className="workflow-node-copy"><small>{node.type.toUpperCase()}</small><strong>{node.name}</strong><em>{node.role}</em></span></article>;})}</div><div className="workflow-footnote"><Radio size={14}/> Worker definitions are live in the Python core; these are role summaries.</div></section>
      <aside className="control-detail"><div className="control-detail-head"><span>EXECUTION GUARANTEES</span><span className="control-preview-tag">SAFE MODE</span></div><div className="control-detail-icon green"><ShieldCheck size={23}/></div><h2>Review before apply.</h2><p className="control-detail-description">Coding agents save proposals to a dedicated run workspace. Testing and review agents report findings but do not execute project code.</p><div className="control-detail-section"><h3><Check size={14}/> Protected boundaries</h3>{["No shell commands from workers","No direct source-project writes","Proposed artifacts stay isolated","Dependency failures block downstream tasks"].map(item=><span className="control-data-chip" key={item}>{item}</span>)}</div></aside>
    </section>
    <footer className="page-foot"><span>DuoAI Studio · Python Master Orchestrator</span><span>Live planning and isolated worker execution</span></footer>
  </div>;
}

const workspaceProjects = [
  { id: "desktop", name: "Desktop experience refresh", initials: "DE", language: "React · TypeScript", branch: "feature/workspace-ui", progress: 68, tasks: "5 of 8 tasks", color: "blue" },
  { id: "api", name: "API integration", initials: "AI", language: "Python · FastAPI", branch: "feature/provider-api", progress: 42, tasks: "3 of 7 tasks", color: "green" },
  { id: "website", name: "Website refresh", initials: "WR", language: "React · Vite", branch: "main", progress: 84, tasks: "8 of 10 tasks", color: "amber" }
];
const workspaceFiles = [
  { id: "app", name: "App.tsx", path: "src / App.tsx", kind: "code", language: "tsx", content: 'import { useState } from "react";\n\nexport function WorkspaceHome() {\n  const [activeTab, setActiveTab] = useState("overview");\n\n  return (\n    <main className="workspace-home">\n      <h1>Project workspace</h1>\n      <p>Keep your work organised.</p>\n    </main>\n  );\n}' },
  { id: "agents", name: "agents.py", path: "backend / agents.py", kind: "code", language: "python", content: 'class AgentRegistry:\n    """Keeps the available worker roles."""\n\n    def __init__(self):\n        self.roles = [\n            "coding",\n            "testing",\n            "review",\n            "research",\n        ]\n\n    def list_roles(self):\n        return self.roles' },
  { id: "readme", name: "README.md", path: "docs / README.md", kind: "text", language: "markdown", content: '# Desktop experience refresh\n\nA focused workspace for planning, implementing, and reviewing project changes.\n\n## Current focus\n\n- Organise project files\n- Track implementation tasks\n- Keep proposed changes reviewable\n\n> Preview content only. No repository files are being edited here.' },
  { id: "config", name: "package.json", path: "root / package.json", kind: "text", language: "json", content: '{\n  "name": "desktop-experience",\n  "private": true,\n  "scripts": {\n    "dev": "vite",\n    "build": "tsc --noEmit && vite build"\n  }\n}' }
];
const workspaceTasks = [
  { id: "task-1", title: "Set up the workspace shell", detail: "Create the main project layout and navigation.", status: "Done", agent: "Coding" },
  { id: "task-2", title: "Add project file explorer", detail: "Show a simple, searchable project structure.", status: "Done", agent: "Coding" },
  { id: "task-3", title: "Build task overview", detail: "Group work by status and show progress.", status: "In progress", agent: "Orchestrator" },
  { id: "task-4", title: "Review responsive layout", detail: "Check narrow screens and dark theme.", status: "To do", agent: "Review" }
];
function WorkspaceScreen({ query }: { query: string }) {
  const [projectId, setProjectId] = useState("desktop");
  const [fileId, setFileId] = useState("app");
  const [taskFilter, setTaskFilter] = useState("All");
  const [liveRoot,setLiveRoot] = useState("");
  const [liveFiles,setLiveFiles] = useState<any[]>([]);
  const [liveTruncated,setLiveTruncated] = useState(false);
  const [liveSelected,setLiveSelected] = useState("");
  const [liveContent,setLiveContent] = useState("");
  const [liveError,setLiveError] = useState("");
  const [liveBusy,setLiveBusy] = useState(false);
  const chooseLiveFolder=async()=>{try{const selected=await window.duoDesktop.chooseProjectFolder();if(selected)setLiveRoot(selected);}catch(e){setLiveError((e as Error).message);}};
  const connectLive = async () => {
    setLiveBusy(true);setLiveError("");setLiveFiles([]);setLiveSelected("");setLiveContent("");setLiveTruncated(false);
    try { const data=await window.duoDesktop.backend.invoke("workspace.inspect",{project_root:liveRoot.trim()});setLiveRoot(data.root);setLiveFiles(data.files||[]);setLiveTruncated(!!data.truncated);setLiveSelected("");setLiveContent(""); }
    catch(e){setLiveError((e as Error).message);} finally {setLiveBusy(false);}
  };
  const openLiveFile = async (path:string) => {
    setLiveBusy(true);setLiveSelected(path);setLiveContent("");setLiveError("");
    try { const data=await window.duoDesktop.backend.invoke("workspace.read",{project_root:liveRoot,path});setLiveContent(data.content); }
    catch(e){setLiveContent("");setLiveError((e as Error).message);} finally {setLiveBusy(false);}
  };
  const project = workspaceProjects.find(item => item.id === projectId) ?? workspaceProjects[0];
  const file = workspaceFiles.find(item => item.id === fileId) ?? workspaceFiles[0];
  const filteredFiles = workspaceFiles.filter(item => [item.name, item.path, item.language].join(" ").toLowerCase().includes(query.toLowerCase()));
  const filteredTasks = workspaceTasks.filter(item => (taskFilter === "All" || item.status === taskFilter) && [item.title, item.detail, item.agent, item.status].join(" ").toLowerCase().includes(query.toLowerCase()));
  const doneCount = workspaceTasks.filter(item => item.status === "Done").length;
  return <div className="content workspace-content">
    <section className="welcome workspace-welcome"><div><label>— PROJECT WORKSPACE</label><h1>Make space for good work.</h1><p>Your project files, tasks and agent hand-offs in one organised view.</p></div><span className="preview">{liveRoot?"● LIVE LOCAL PROJECT":"● CONNECT A PROJECT FOLDER"}</span></section>
    <section className="master-console">
      <div className="master-console-head"><div><span className="section-kicker">LIVE LOCAL FILES</span><h2>Connect your real project</h2><p>Inspect up to 500 local files and open UTF-8 text files in read-only mode.</p></div><span className="master-console-mark"><FolderKanban size={21}/></span></div>
      <input className="master-path-input" value={liveRoot} onChange={e=>setLiveRoot(e.target.value)} placeholder="Absolute project folder path"/><button type="button" className="master-path-browse" onClick={chooseLiveFolder}>Browse folders…</button>
      <div className="master-console-actions"><small><LockKeyhole size={13}/> Read-only file access · symlinks skipped</small><button onClick={connectLive} disabled={liveBusy||!liveRoot.trim()}>{liveBusy?<LoaderCircle size={14} className="spin"/>:<Folder size={14}/>} Connect folder</button></div>
      {liveError&&<p className="master-error">{liveError}</p>}
      {liveFiles.length>0&&<div className="workspace-main-grid"><section className="workspace-files-panel"><div className="workspace-panel-heading"><div><label>LIVE FILE INVENTORY</label><h2>Files <span>{liveFiles.length}</span></h2></div></div>{liveTruncated&&<p className="workspace-inventory-note">Showing the first 500 files. Some project files may not be listed.</p>}<div className="workspace-file-list">{liveFiles.filter(file=>file.path.toLowerCase().includes(query.toLowerCase())).map(file=><button key={file.path} disabled={!file.readable} aria-pressed={liveSelected===file.path} aria-label={file.readable?"Open "+file.path:file.path+" is too large to preview"} className={liveSelected===file.path?"workspace-file active":"workspace-file"} onClick={()=>openLiveFile(file.path)}><span className="workspace-file-icon"><FileCode2 size={15}/></span><span><strong>{file.path}</strong><small>{file.size.toLocaleString()} bytes{file.readable?"":" · Too large to preview"}</small></span><ChevronRight size={14}/></button>)}</div></section><section className="workspace-editor-panel"><div className="workspace-editor-top"><span className="workspace-editor-tab">{liveSelected||"Select a file"}</span><span className="workspace-readonly">READ ONLY</span></div><div className="workspace-code-area"><pre><code>{liveBusy?"Loading…":liveContent||"Choose a file from the live inventory."}</code></pre></div></section></div>}
    </section>
    {!liveRoot&&<>
    <section className="workspace-project-strip">
      <div className="workspace-project-picker"><span className={"workspace-project-mark " + project.color}>{project.initials}</span><div><small>ACTIVE PROJECT</small><strong>{project.name}</strong><em>{project.language}</em></div><ChevronDown size={15}/></div>
      <div className="workspace-project-meta"><span><GitBranch size={14}/>{project.branch}</span><span><CircleDot size={13}/>{project.tasks}</span></div>
      <div className="workspace-progress"><div><span>Project progress</span><b>{project.progress}%</b></div><i><span style={{width: project.progress + "%"}}/></i></div>
    </section>
    <div className="workspace-project-tabs" role="group" aria-label="Choose sample project">
      {workspaceProjects.map(item => <button key={item.id} className={projectId === item.id ? "active" : ""} onClick={() => { setProjectId(item.id); setFileId("app"); }}>{item.name}</button>)}
    </div>
    <div className="workspace-main-grid">
      <section className="workspace-files-panel">
        <div className="workspace-panel-heading"><div><label>PROJECT EXPLORER</label><h2>Files <span>{filteredFiles.length}</span></h2></div><button className="workspace-quiet-action" aria-label="Add file (preview only)" title="Preview only"><Plus size={16}/></button></div>
        <div className="workspace-root"><Folder size={15}/><strong>{project.id === "desktop" ? "desktop-experience" : project.id === "api" ? "api-integration" : "website-refresh"}</strong><ChevronDown size={14}/></div>
        <div className="workspace-file-list">
          {filteredFiles.map(item => <button key={item.id} className={fileId === item.id ? "workspace-file active" : "workspace-file"} onClick={() => setFileId(item.id)}><span className="workspace-file-icon">{item.kind === "code" ? <FileCode2 size={15}/> : <FileText size={15}/>}</span><span><strong>{item.name}</strong><small>{item.path}</small></span><ChevronRight size={14}/></button>)}
          {!filteredFiles.length && <p className="workspace-no-results">No files match this search.</p>}
        </div>
        <div className="workspace-explorer-foot"><span>4 sample files</span><span>Read-only preview</span></div>
      </section>
      <section className="workspace-editor-panel">
        <div className="workspace-editor-top"><div className="workspace-editor-tabs"><span className="workspace-editor-tab"><FileCode2 size={14}/>{file.name}<i/></span></div><span className="workspace-readonly"><CircleCheck size={13}/> Preview file</span></div>
        <div className="workspace-file-path">{project.name} <ChevronRight size={12}/> {file.path}</div>
        <div className="workspace-code-area"><div className="workspace-line-numbers">{file.content.split("\n").map((_,index)=><span key={index}>{index+1}</span>)}</div><pre><code>{file.content}</code></pre></div>
        <div className="workspace-editor-foot"><span>{file.language.toUpperCase()}</span><span>Sample content · Not connected to disk</span></div>
      </section>
    </div>
    <section className="workspace-tasks-panel">
      <div className="workspace-panel-heading"><div><label>EXECUTION PLAN</label><h2>Task board <span>{doneCount}/{workspaceTasks.length} complete</span></h2></div><div className="workspace-task-filters">{["All","To do","In progress","Done"].map(item=><button key={item} className={taskFilter === item ? "active" : ""} onClick={()=>setTaskFilter(item)}>{item}</button>)}</div></div>
      <div className="workspace-task-list">{filteredTasks.map(task=><article className="workspace-task" key={task.id}><span className={"workspace-task-status " + task.status.toLowerCase().replace(" ","-")}>{task.status === "Done" ? <CircleCheck size={16}/> : task.status === "In progress" ? <Play size={14}/> : <CircleDashed size={16}/>}</span><div className="workspace-task-copy"><strong>{task.title}</strong><small>{task.detail}</small></div><span className="workspace-task-agent"><Bot size={13}/>{task.agent}</span><span className={"workspace-task-pill " + task.status.toLowerCase().replace(" ","-")}>{task.status}</span></article>)}{!filteredTasks.length && <p className="workspace-no-results">No tasks match this filter or search.</p>}</div>
    </section>
    </>}
    <section className="workspace-terminal-note"><span><Terminal size={16}/></span><div><strong>Agent changes stay reviewable</strong><p>Use Master Control Room to plan work, inspect isolated coding proposals, run checks and apply changes with backups. Live file browsing here remains read-only.</p></div><span className="workspace-bridge-tag">PROPOSAL WORKFLOW CONNECTED</span></section>
    <footer className="page-foot"><span>DuoAI Studio · Live project workspace</span><span>Live files are read-only · Changes flow through reviewed proposals</span></footer>
  </div>;
}


const reviewItems = [
  { id:"desktop-ui", title:"Polish responsive workspace layout", project:"Desktop experience refresh", author:"Coding Agent", branch:"feature/workspace-ui", status:"Needs review", files:3, additions:46, deletions:12, summary:"Tightens the project explorer and editor layout across smaller window sizes.", findings:[{level:"Note",title:"Responsive breakpoint added",detail:"The file explorer switches to a stacked layout on narrower windows."},{level:"Check",title:"Reduced-motion support",detail:"Interactive transitions respect the operating system motion preference."}], diff:[{file:"src/components/Workspace.tsx",change:"@@ layout\n- grid-template-columns: 260px 1fr;\n+ grid-template-columns: minmax(220px, .72fr) minmax(0, 1.6fr);\n\n+ // Keep the editor readable on narrow windows\n+ @media (max-width: 850px) {\n+   .workspace-main-grid { grid-template-columns: 1fr; }\n+ }"}]},
  { id:"provider-config", title:"Add provider configuration validation", project:"API integration", author:"Coding Agent", branch:"feature/provider-validation", status:"Needs review", files:2, additions:31, deletions:4, summary:"Adds clearer validation messages for incomplete provider settings.", findings:[{level:"Warning",title:"Credential handling needs confirmation",detail:"Confirm secrets are never written to logs or returned in validation messages."},{level:"Note",title:"Input validation added",detail:"Required fields are checked before the provider configuration is accepted."}], diff:[{file:"backend/providers/config.py",change:"@@ validation\n+ def validate_provider(config):\n+     required = (\"provider\", \"model\")\n+     missing = [key for key in required if not config.get(key)]\n+     if missing:\n+         raise ValueError(\"Missing provider settings\")"}]},
  { id:"docs-refresh", title:"Update project setup guide", project:"Website refresh", author:"Research Agent", branch:"docs/setup-guide", status:"Approved", files:1, additions:18, deletions:3, summary:"Clarifies the local setup steps and documents the current development workflow.", findings:[{level:"Note",title:"Documentation-only change",detail:"No application runtime code is changed in this proposal."}], diff:[{file:"README.md",change:"@@ local setup\n+ ## Local development\n+ Install dependencies, then run the desktop UI from its own folder.\n+ The Python backend remains a separate process during this preview phase."}]}
];
function LiveWorkerRuns() {
  const [runs,setRuns]=useState<any[]>([]);
  const [loading,setLoading]=useState(true);
  const [error,setError]=useState("");
  const load=async()=>{setLoading(true);setError("");try{const data=await window.duoDesktop.backend.invoke("runs.list_all");setRuns(data.runs||[]);}catch(e){setError((e as Error).message);}finally{setLoading(false);}};
  useEffect(()=>{load();},[]);
  return <section className="live-runs-panel"><header><div><span className="section-kicker">LIVE PYTHON WORKER RUNS</span><h2>Generated proposals</h2><p>Real isolated worker outputs saved by the Python backend.</p></div><button onClick={load} disabled={loading}><RefreshCw size={14} className={loading?"spin":""}/> Refresh</button></header>
    {error&&<p className="projects-error">{error}</p>}
    {loading&&!runs.length?<p className="live-runs-empty">Loading saved worker runs…</p>:!runs.length?<p className="live-runs-empty">No worker runs yet. Create a plan and run workers in Master Orchestrator to see proposals here.</p>:<div className="live-runs-list">{runs.map(run=><article className="live-run-card" key={run.run_id}><div className="live-run-head"><span><b>Run {run.run_id.slice(0,8)}</b><small>{run.project_id==="adhoc"?"Ad hoc run":"Project "+run.project_id}</small><small>{run.created_at?new Date(run.created_at*1000).toLocaleString():"Legacy run"}</small></span><span className="live-run-count">{run.completed}/{run.results.length} completed</span></div><div className="live-run-results">{run.results.map((item:any)=><details key={item.task_id}><summary><span>{item.task_id} · {item.role}</span><em className={item.status}>{item.status}</em></summary><p>{item.error||item.output||"No worker output."}</p>{item.artifacts?.length>0&&<small>Proposed artifacts: {item.artifacts.join(", ")}</small>}</details>)}</div><small className="live-run-safety">Source project modified: {String(run.source_project_modified)} · Commands executed: {String(run.commands_executed)}</small></article>)}</div>}
  </section>;
}

function ReviewCenter({ query }: { query: string }) {
  const [runs,setRuns]=useState<any[]>([]);
  const [selectedRunId,setSelectedRunId]=useState("");
  const [filter,setFilter]=useState("All roles");
  const [loading,setLoading]=useState(true);
  const [error,setError]=useState("");
  const load=async()=>{
    setLoading(true);setError("");
    try{
      const data=await window.duoDesktop.backend.invoke("runs.list_all");
      const next=data.runs||[];
      setRuns(next);
      setSelectedRunId(current=>next.some((run:any)=>run.run_id===current)?current:next[0]?.run_id||"");
    }catch(e){setError((e as Error).message);}
    finally{setLoading(false);}
  };
  useEffect(()=>{load();},[]);
  const selectedRun=runs.find(run=>run.run_id===selectedRunId);
  const results=(selectedRun?.results||[]).filter((item:any)=>
    (filter==="All roles"||item.role===filter.toLowerCase())&&
    [item.task_id,item.role,item.provider,item.status,item.output,item.error,(item.artifacts||[]).join(" ")].join(" ").toLowerCase().includes(query.toLowerCase())
  );
  const reviewCount=runs.reduce((count,run)=>count+(run.results||[]).filter((item:any)=>item.role==="review").length,0);
  const codingCount=runs.reduce((count,run)=>count+(run.results||[]).filter((item:any)=>item.role==="coding"&&item.artifacts?.length).length,0);
  return <div className="content review-content">
    <section className="welcome review-welcome"><div><label>— QUALITY GATE</label><h1>Review real agent work.</h1><p>Inspect persisted coding proposals, independent review reports and test-agent findings from your actual runs.</p></div><button className="master-path-browse" onClick={load} disabled={loading}><RefreshCw size={14} className={loading?"spin":""}/> Refresh runs</button></section>
    <section className="review-summary">
      <article><span className="review-summary-icon pending"><GitPullRequest size={17}/></span><div><strong>{runs.length.toString().padStart(2,"0")}</strong><small>Saved runs</small></div></article>
      <article><span className="review-summary-icon approved"><Code2 size={17}/></span><div><strong>{codingCount.toString().padStart(2,"0")}</strong><small>Coding proposals</small></div></article>
      <article><span className="review-summary-icon findings"><ShieldCheck size={17}/></span><div><strong>{reviewCount.toString().padStart(2,"0")}</strong><small>Review reports</small></div></article>
      <span className="review-summary-note"><CircleDot size={13}/> Loaded from local Python storage</span>
    </section>
    {error&&<p className="master-error">{error}</p>}
    {loading&&runs.length===0?<p className="live-runs-empty">Loading persisted agent runs…</p>:!runs.length?<section className="review-detail review-no-selection"><GitPullRequest size={26}/><strong>No agent runs yet</strong><span>Create a plan and run coding, testing and review agents in Master Control Room.</span></section>:
    <div className="review-layout">
      <section className="review-queue">
        <div className="review-section-head"><div><label>PERSISTED RUNS</label><h2>Execution history <span>{runs.length}</span></h2></div></div>
        {runs.map(run=><button key={run.run_id} className={selectedRunId===run.run_id?"review-proposal selected":"review-proposal"} onClick={()=>setSelectedRunId(run.run_id)}>
          <span className="review-proposal-icon"><GitCommit size={17}/></span><span className="review-proposal-copy"><strong>Run {run.run_id.slice(0,8)}</strong><small>{run.project_id==="adhoc"?"Ad hoc":("Project "+run.project_id)} · {run.status}</small><em><Bot size={12}/>{run.completed||0}/{(run.results||[]).length} completed</em></span>
        </button>)}
      </section>
      <section className="review-detail">
        {selectedRun&&<>
          <div className="review-detail-top"><div><span className="review-project-label">PERSISTED WORKER RUN</span><h2>Run {selectedRun.run_id.slice(0,12)}</h2><p><FolderKanban size={13}/>{selectedRun.project_id==="adhoc"?"Ad hoc workspace":"Project "+selectedRun.project_id}<span>·</span><CircleDot size={13}/>{selectedRun.status}</p></div></div>
          <div className="review-change-stats"><span><Code2 size={14}/>{(selectedRun.results||[]).filter((item:any)=>item.role==="coding").length} coding tasks</span><span><FlaskConical size={14}/>{(selectedRun.results||[]).filter((item:any)=>item.role==="testing").length} testing tasks</span><span><ShieldCheck size={14}/>{(selectedRun.results||[]).filter((item:any)=>item.role==="review").length} review tasks</span></div>
          <div className="review-tabs">{["All roles","Coding","Testing","Review","Research"].map(item=><button key={item} className={filter===item?"active":""} onClick={()=>setFilter(item)}>{item}</button>)}</div>
          <div className="review-diff-list">
            {results.map((item:any)=><article className="review-diff-file" key={item.task_id}>
              <div><FileCode2 size={14}/><strong>{item.task_id}</strong><span>{item.role} · {item.provider} · {item.status}</span></div>
              {item.error&&<p className="master-error">{item.error}</p>}
              <pre>{item.output||"No worker output."}</pre>
              {item.artifacts?.length>0&&<p>Saved proposal files: {item.artifacts.join(", ")}</p>}
            </article>)}
            {!results.length&&<p className="review-empty">No results for this role or search.</p>}
          </div>
          <div className="review-safety-note"><span><ShieldCheck size={17}/></span><div><strong>Human approval remains explicit.</strong><p>These are actual persisted worker reports. Coding artifacts remain isolated until you inspect and apply them in Master Control Room; application creates backups and supports rollback.</p></div></div>
        </>}
      </section>
    </div>}
    <footer className="page-foot"><span>DuoAI Studio · Live review workspace</span><span>Real saved worker output · No sample approvals</span></footer>
  </div>;
}

function ProjectsScreen({ query, onOpenWorkspace }: { query:string; onOpenWorkspace:()=>void }) {
  const [projects,setProjects]=useState<any[]>([]);
  const [selectedId,setSelectedId]=useState<string|null>(null);
  const [newName,setNewName]=useState("");
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState("");
  const load=async()=>{const data=await window.duoDesktop.backend.invoke("projects.list");setProjects(data.projects);setSelectedId(current=>current??data.projects[0]?.id??null);};
  useEffect(()=>{load().catch(e=>setError(e.message));},[]);
  const create=async()=>{
    if(!newName.trim()||busy)return;
    setBusy(true);setError("");
    try{const data=await window.duoDesktop.backend.invoke("projects.create",{name:newName.trim()});setProjects(old=>[...old,data.project].sort((x,y)=>x.name.localeCompare(y.name)));setSelectedId(data.project.id);setNewName("");}
    catch(e){setError((e as Error).message);}finally{setBusy(false);}
  };
  const visible=projects.filter(project=>(project.name+" "+(project.prompt||"")).toLowerCase().includes(query.toLowerCase()));
  const selected=visible.find(project=>project.id===selectedId)??visible[0];
  const totalTasks=projects.reduce((sum,p)=>sum+(p.tasks?.length||0),0);
  const completedTasks=projects.reduce((sum,p)=>sum+(p.tasks||[]).filter((t:any)=>!!t.output).length,0);
  return <div className="content projects-content">
    <section className="welcome projects-welcome"><div><label>— YOUR WORK</label><h1>Every project, in one place.</h1><p>Projects are read from your local DuoAI Python workspace.</p></div><span className="preview">● LIVE LOCAL PROJECTS</span></section>
    <section className="projects-summary">
      <article><span className="projects-summary-icon"><FolderKanban size={17}/></span><div><strong>{String(projects.length).padStart(2,"0")}</strong><small>Local projects</small></div></article>
      <article><span className="projects-summary-icon"><ListChecks size={17}/></span><div><strong>{String(totalTasks).padStart(2,"0")}</strong><small>Saved tasks</small></div></article>
      <article><span className="projects-summary-icon"><Check size={17}/></span><div><strong>{String(completedTasks).padStart(2,"0")}</strong><small>Tasks with output</small></div></article>
      <div className="projects-connection"><CircleDot size={14}/><span>Synced with ~/.duoai/projects</span></div>
    </section>
    <div className="projects-toolbar"><div className="projects-create"><input aria-label="New project name" maxLength={100} value={newName} onChange={e=>setNewName(e.target.value)} onKeyDown={e=>{if(e.key==="Enter")create();}} placeholder="Name a new project…"/><button onClick={create} disabled={busy||!newName.trim()}><Plus size={14}/> New project</button></div><span>{visible.length} {visible.length===1?"project":"projects"}</span></div>
    {error&&<p className="projects-error">{error}</p>}
    <div className="projects-layout">
      <section className="projects-grid" aria-label="Local project directory">
        {visible.map(project=>{
          const tasks=project.tasks||[];const done=tasks.filter((t:any)=>!!t.output).length;const progress=tasks.length?Math.round(done/tasks.length*100):0;
          return <button key={project.id} className={selected?.id===project.id?"project-card selected":"project-card"} onClick={()=>setSelectedId(project.id)} aria-pressed={selected?.id===project.id}>
            <div className="project-card-top"><span className="project-card-mark blue">{project.name.slice(0,2).toUpperCase()}</span><span className={"project-status "+(tasks.length?"in-progress":"new")}>{tasks.length?"Active":"New"}</span></div>
            <strong>{project.name}</strong><p>{project.prompt||"No project brief saved yet. Open the workspace to begin planning."}</p>
            <div className="project-card-stack">Local Python project · {project.id}</div>
            <div className="project-card-progress"><span>Tasks with output</span><b>{progress}%</b></div><div className="project-card-track"><i style={{width:progress+"%"}}/></div>
            <div className="project-card-foot"><span><Check size={12}/>{done} / {tasks.length} tasks with output</span><span>{(project.log||[]).length} saved result entries</span></div>
          </button>;
        })}
        {!visible.length&&<div className="projects-empty">{projects.length?"No projects match this search.":"No local projects yet. Create one above to get started."}</div>}
      </section>
      {selected?<aside className="project-inspector">
        <div className="project-inspector-head"><span>LOCAL PROJECT</span><span>PYTHON CORE</span></div>
        <span className="project-inspector-mark blue">{selected.name.slice(0,2).toUpperCase()}</span>
        <h2>{selected.name}</h2><p>{selected.prompt||"This project does not have a saved brief yet."}</p>
        <div className="project-inspector-status"><span className="project-status in-progress">{(selected.tasks||[]).length?"Active":"New"}</span><small>{(selected.log||[]).length} saved result entries</small></div>
        <div className="project-inspector-progress"><div><span>Tasks with output</span><b>{(selected.tasks||[]).length?Math.round((selected.tasks||[]).filter((t:any)=>!!t.output).length/selected.tasks.length*100):0}%</b></div><i><span style={{width:((selected.tasks||[]).length?Math.round((selected.tasks||[]).filter((t:any)=>!!t.output).length/selected.tasks.length*100):0)+"%"}}/></i></div>
        <div className="project-inspector-section"><label>PROJECT ID</label><strong>{selected.id}</strong></div>
        <div className="project-inspector-section"><label>SAVED TASKS</label><strong>{(selected.tasks||[]).length}</strong></div>
        <div className="project-inspector-section"><label>LOCAL STORAGE</label><strong>~/.duoai/projects</strong></div>
        <button className="project-open-workspace" onClick={onOpenWorkspace}>Open workspace <ArrowUpRight size={15}/></button>
        <small className="project-inspector-note">Project records are live. Workspace file editing is not connected yet.</small>
      </aside>:<aside className="project-inspector project-inspector-empty">Select a project to see its overview.</aside>}
    </div>
    <footer className="page-foot"><span>DuoAI Studio · Local project directory</span><span>Project records from the existing Python core</span></footer>
  </div>;
}
type ProviderInfo = { id:string; label:string; connected:boolean; model:string; models:string[]; master:boolean };
function ProviderSettings() {
  const [providers,setProviders]=useState<ProviderInfo[]>([]);
  const [master,setMaster]=useState("gemini");
  const [selected,setSelected]=useState("gemini");
  const [apiKey,setApiKey]=useState("");
  const [model,setModel]=useState("");
  const [busy,setBusy]=useState("");
  const [message,setMessage]=useState("");
  const [error,setError]=useState("");
  const active=providers.find(item=>item.id===selected);
  const modelOptions=active?[...new Set([active.model,...(active.models||[])])]:[];
  const refresh=async()=>{
    const data=await window.duoDesktop.backend.invoke("providers.list");
    setProviders(data.providers);
    setMaster(data.master_provider);
    const current=data.providers.find((item:ProviderInfo)=>item.id===selected)??data.providers[0];
    if(current)setModel(current.model);
  };
  useEffect(()=>{refresh().catch(e=>setError(e.message));},[]);
  useEffect(()=>{if(active)setModel(active.model);},[selected]);
  const save=async()=>{
    setBusy("save");setError("");setMessage("");
    try{const data=await window.duoDesktop.backend.invoke("providers.save",{provider:selected,api_key:apiKey,model,make_master:master===selected});setProviders(data.providers);setMaster(data.master_provider);setApiKey("");setMessage("Saved securely in the operating system credential vault.");}
    catch(e){setError((e as Error).message);}finally{setBusy("");}
  };
  const test=async()=>{
    setBusy("test");setError("");setMessage("");
    try{const data=await window.duoDesktop.backend.invoke("providers.test",{provider:selected});setProviders(old=>old.map(item=>item.id===selected?{...item,connected:true,models:data.models}:item));setMessage("Connection verified · "+data.models.length+" models available.");}
    catch(e){setError((e as Error).message);}finally{setBusy("");}
  };
  const remove=async()=>{
    setBusy("remove");setError("");setMessage("");
    try{const data=await window.duoDesktop.backend.invoke("providers.remove",{provider:selected});setProviders(data.providers);setMaster(data.master_provider||master);setApiKey("");setMessage(data.master_provider!==selected?"Provider key removed. Master Orchestrator switched to "+data.master_provider+".":"Provider key removed from the credential vault.");}
    catch(e){setError((e as Error).message);}finally{setBusy("");}
  };
  return <><div className="settings-panel-head"><div><label>OFFICIAL PROVIDER CONNECTIONS</label><h2>AI providers</h2><p>Credentials are stored by Python in your operating system’s secure credential vault.</p></div><span className="settings-preview-tag">PYTHON CORE</span></div>
    <div className="provider-settings-layout">
      <div className="provider-picker">{providers.map(item=><button key={item.id} className={selected===item.id?"provider-choice selected":"provider-choice"} onClick={()=>{setSelected(item.id);setMessage("");setError("");}}><span className="provider-choice-mark">{item.label.slice(0,1)}</span><span><b>{item.label}</b><small>{item.connected?"Connected":"Not connected"}</small></span><i className={item.connected?"connected":""}/></button>)}</div>
      <div className="provider-editor">
        {active&&<><div className="provider-editor-title"><div><span className="provider-live-dot" data-connected={active.connected}/><b>{active.label}</b></div><small>{active.connected?"CREDENTIAL SAVED":"SETUP REQUIRED"}</small></div>
          <label className="provider-field-label">MODEL</label><select value={model} onChange={e=>setModel(e.target.value)}>{modelOptions.map(item=><option key={item} value={item}>{item}</option>)}</select>
          <label className="provider-field-label">API KEY <span>OPTIONAL IF ALREADY SAVED</span></label><input type="password" autoComplete="off" spellCheck={false} placeholder={active.connected?"Enter a new key to replace the saved one":"Paste your provider API key"} value={apiKey} onChange={e=>setApiKey(e.target.value)}/>
          <label className="provider-master-toggle"><input type="radio" checked={master===selected} onChange={()=>setMaster(selected)}/> Use this provider for Master Orchestrator</label>
          <div className="provider-actions"><button onClick={save} disabled={!!busy||!model.trim()}>{busy==="save"?<LoaderCircle size={14} className="spin"/>:<LockKeyhole size={14}/>} Save securely</button><button onClick={test} disabled={!!busy||!active.connected}><RefreshCw size={14} className={busy==="test"?"spin":""}/> Test connection</button>{active.connected&&<button className="provider-remove" onClick={remove} disabled={!!busy}>Remove key</button>}</div>
          {message&&<p className="provider-feedback success"><Check size={14}/>{message}</p>}{error&&<p className="provider-feedback error">{error}</p>}
          <p className="provider-security-note"><ShieldCheck size={14}/> Keys are never returned to the renderer, written to local storage, or included in logs.</p>
        </>}
      </div>
    </div>
  </>;
}

function DashboardReviewSpotlight({onOpen}:{onOpen:()=>void}) {
  const [count,setCount]=useState(0);
  const [loading,setLoading]=useState(true);
  useEffect(()=>{
    let active=true;
    window.duoDesktop.backend.invoke("runs.list_all").then(data=>{
      if(!active)return;
      const total=(data.runs||[]).reduce((sum:number,run:any)=>sum+(run.results||[]).filter((item:any)=>item.role==="coding"&&item.status==="completed"&&(item.artifacts||[]).length>0).length,0);
      setCount(total);
    }).catch(()=>{}).finally(()=>{if(active)setLoading(false);});
    return ()=>{active=false;};
  },[]);
  return <article className="editorial-panel review-spotlight">
    <span className="section-kicker">04 — NEEDS ATTENTION</span>
    <div className="review-spotlight-count">{loading?"—":String(count).padStart(2,"0")}</div>
    <h3>Proposals ready</h3>
    <p>Completed coding outputs waiting for a review in the proposal workspace.</p>
    <button onClick={onOpen}>Open review centre <ArrowUpRight size={15}/></button>
  </article>;
}

function DashboardProviderSummary() {
  const [providers,setProviders]=useState<ProviderInfo[]>([]);
  const [loading,setLoading]=useState(true);
  const [error,setError]=useState("");
  useEffect(()=>{
    let active=true;
    window.duoDesktop.backend.invoke("providers.list").then(data=>{
      if(!active)return;
      setProviders(data.providers||[]);
    }).catch(e=>{if(active)setError((e as Error).message);}).finally(()=>{if(active)setLoading(false);});
    return ()=>{active=false;};
  },[]);
  const connected=providers.filter(item=>item.connected).length;
  const master=providers.find(item=>item.master);
  return <article className="editorial-panel provider-panel">
    <header className="editorial-panel-head"><div><span className="section-kicker">05 — PROVIDER LAYER</span><h2>Provider connections</h2></div><span className="setup-state" aria-live="polite">{loading?"CHECKING":connected+" CONNECTED"}</span></header>
    {providers.slice(0,4).map(item=><div className="provider-row" key={item.id}><span className="provider-monogram">{item.label.slice(0,1)}</span><span><b>{item.label}</b><small>{item.id===master?.id?"Master provider · ":""}{item.model}</small></span><em>{item.connected?"Connected":"Not connected"}</em></div>)}
    {!providers.length&&<p className="empty">{error||(loading?"Loading provider status…":"Provider status is unavailable.")}</p>}
    <footer className="editorial-panel-foot"><span>{connected} of {providers.length} providers connected</span><span>{master?"Master: "+master.label:"No Master provider selected"}</span></footer>
  </article>;
}

function DashboardThroughput() {
  const [runs,setRuns]=useState<any[]>([]);
  const [loading,setLoading]=useState(true);
  useEffect(()=>{
    let active=true;
    window.duoDesktop.backend.invoke("runs.list_all").then(data=>{if(active)setRuns(data.runs||[]);})
      .catch(()=>{}).finally(()=>{if(active)setLoading(false);});
    return ()=>{active=false;};
  },[]);
  const days=Array.from({length:7},(_,index)=>{const date=new Date();date.setHours(0,0,0,0);date.setDate(date.getDate()-(6-index));return date;});
  const counts=days.map(day=>runs.reduce((sum,run)=>sum+(run.results||[]).filter((item:any)=>item.status==="completed"&&run.created_at&&new Date(run.created_at*1000).toDateString()===day.toDateString()).length,0));
  const total=counts.reduce((sum,value)=>sum+value,0);
  const max=Math.max(1,...counts);
  return <article className="editorial-panel throughput-panel">
    <header className="editorial-panel-head"><div><span className="section-kicker">02 — DELIVERY RHYTHM</span><h2>Task throughput</h2><p>Completed worker tasks over the last seven days.</p></div><span className="chart-period">7 DAYS</span></header>
    <div className="throughput-summary"><strong>{loading?"—":total}</strong><span>completed tasks<br/><b>From saved local worker runs</b></span></div>
    <div className="chart" role="img" aria-label={"Completed tasks by day: "+counts.join(", ")}>
      {counts.map((count,index)=><div key={days[index].toISOString()}><i style={{height:(count?Math.max(8,count/max*70):4)+"px"}}/><small>{days[index].toLocaleDateString(undefined,{weekday:"short"}).toUpperCase()}</small></div>)}
    </div>
    <div className="chart-legend"><span><i/> Completed worker tasks</span><small>{loading?"Loading local history…":"Based on saved run timestamps"}</small></div>
  </article>;
}

function DashboardRecentActivity() {
  const [runs,setRuns]=useState<any[]>([]);
  const [loading,setLoading]=useState(true);
  const [error,setError]=useState("");
  useEffect(()=>{
    let active=true;
    window.duoDesktop.backend.invoke("runs.list_all").then(data=>{
      if(active)setRuns(data.runs||[]);
    }).catch(e=>{if(active)setError((e as Error).message);}).finally(()=>{if(active)setLoading(false);});
    return ()=>{active=false;};
  },[]);
  const entries=runs.flatMap(run=>(run.results||[]).map((item:any)=>({...item,run_id:run.run_id,created_at:run.created_at})))
    .sort((a,b)=>(b.created_at||0)-(a.created_at||0)).slice(0,4);
  return <section className="editorial-panel activity-panel">
    <header className="editorial-panel-head"><div><span className="section-kicker">06 — RECENT SIGNAL</span><h2>Worker activity</h2><p>Latest persisted results from local agent runs.</p></div><span className="sample-pill">LOCAL HISTORY</span></header>
    <div className="editorial-activity-list" aria-live="polite" aria-relevant="additions text">
      {entries.map(item=><div className="editorial-activity-row" key={item.run_id+":"+item.task_id}><span className="activity-monogram">{String(item.role||"W").slice(0,2).toUpperCase()}</span><span className="activity-copy"><b>{item.task_id} · {item.role}</b><small>Run {String(item.run_id).slice(0,8)} · {item.created_at?new Date(item.created_at*1000).toLocaleString():"Legacy run"}</small></span><em className={"worker-status-"+String(item.status||"unknown").replace(/[^a-z-]/g,"")}>{item.status}</em><span className="activity-age">{item.status==="completed"?"DONE":item.status==="failed"?"FAILED":"UPDATE"}</span></div>)}
      {!entries.length&&<p className="empty">{loading?"Loading local worker history…":error||"No worker activity yet. Run a task in Master Control Room to see it here."}</p>}
    </div>
  </section>;
}

function SettingsScreen({ query, theme, onThemeChange, lowEffects, onLowEffectsChange, backendStatus }: { query:string; theme:"light"|"dark"; onThemeChange:(value:"light"|"dark")=>void; lowEffects:boolean; onLowEffectsChange:(value:boolean)=>void; backendStatus:"checking"|"online"|"offline" }) {
  const [section,setSection]=useState("Appearance");
  const [notifications,setNotifications]=useState({reviews:true,agentUpdates:true,projectActivity:false,weeklySummary:true});
  const [privacy,setPrivacy]=useState({localHistory:true,diagnostics:false});
  const sections=[{name:"Profile",icon:Users,description:"Your workspace identity"},{name:"Appearance",icon:Sparkles,description:"Theme and motion"},{name:"AI providers",icon:KeyRound,description:"Secure API connections"},{name:"Notifications",icon:Bell,description:"Choose what appears"},{name:"Privacy & security",icon:ShieldCheck,description:"Local data and diagnostics"},{name:"Workspace",icon:FolderKanban,description:"Workspace preferences"}];
  const visibleSections=sections.filter(item=>(item.name+" "+item.description).toLowerCase().includes(query.toLowerCase()));
  const toggle=(group:"notifications"|"privacy",key:string,value:boolean)=> {
    if(group==="notifications") setNotifications(old=>({...old,[key]:value}));
    else setPrivacy(old=>({...old,[key]:value}));
  };
  const Switch=({checked,onChange,label}:{checked:boolean;onChange:(value:boolean)=>void;label:string})=><button className={"settings-switch "+(checked?"enabled":"")} role="switch" aria-checked={checked} aria-label={label} onClick={()=>onChange(!checked)}><i/></button>;
  const Row=({title,description,checked,onChange}:{title:string;description:string;checked:boolean;onChange:(value:boolean)=>void})=><div className="settings-row"><div><strong>{title}</strong><p>{description}</p></div><Switch checked={checked} onChange={onChange} label={title}/></div>;
  return <div className="content settings-content">
    <section className="welcome settings-welcome"><div><label>— PREFERENCES</label><h1>Make Duo feel like yours.</h1><p>Manage the desktop preview’s appearance and workspace preferences.</p></div><span className="preview">● UI PREVIEW · LOCAL SETTINGS</span></section>
    <div className="settings-layout">
      <aside className="settings-nav"><div className="settings-nav-title">SETTINGS</div>{visibleSections.map(item=><button key={item.name} className={section===item.name?"selected":""} onClick={()=>setSection(item.name)}><item.icon size={16}/><span><b>{item.name}</b><small>{item.description}</small></span><ChevronRight size={14}/></button>)}</aside>
      <section className="settings-panel">
        {section==="Profile"&&<><div className="settings-panel-head"><div><label>YOUR PROFILE</label><h2>Personal workspace</h2><p>Basic identity shown in this local preview.</p></div><span className="settings-preview-tag">PREVIEW</span></div><div className="settings-profile"><span>S</span><div><strong>Studio owner</strong><small>Local preview account</small></div></div><div className="settings-info"><label>DISPLAY NAME</label><strong>Studio owner</strong><small>Profile editing and account sync are not connected yet.</small></div><div className="settings-info"><label>WORKSPACE</label><strong>Personal workspace</strong><small>Free workspace · sample information</small></div></>}
        {section==="AI providers"&&<ProviderSettings/>}
        {section==="Appearance"&&<><div className="settings-panel-head"><div><label>DISPLAY</label><h2>Appearance</h2><p>Choose a comfortable look for your workspace.</p></div><span className="settings-preview-tag">ACTIVE PREVIEW</span></div><div className="settings-group"><h3>Theme</h3><p>Switch between light and dark appearance.</p><div className="theme-choices"><button className={theme==="light"?"chosen":""} onClick={()=>onThemeChange("light")}><span className="theme-swatch light-swatch"><i/><i/><i/></span><b>Light</b>{theme==="light"&&<Check size={14}/>}</button><button className={theme==="dark"?"chosen":""} onClick={()=>onThemeChange("dark")}><span className="theme-swatch dark-swatch"><i/><i/><i/></span><b>Dark</b>{theme==="dark"&&<Check size={14}/>}</button></div></div><div className="settings-group"><h3>Motion and effects</h3><p>Reduce decorative movement and transitions.</p><Row title="Low effects mode" description="Use calmer transitions and reduce visual effects." checked={lowEffects} onChange={onLowEffectsChange}/><div className="settings-note">The operating system’s reduced-motion preference is also respected where supported.</div></div></>}
        {section==="Notifications"&&<><div className="settings-panel-head"><div><label>UPDATES</label><h2>Notifications</h2><p>Choose which preview notifications you would like to see.</p></div><span className="settings-preview-tag">LOCAL ONLY</span></div><div className="settings-group"><h3>Activity notifications</h3><Row title="Review requests" description="When a proposal is ready for your review." checked={notifications.reviews} onChange={v=>toggle("notifications","reviews",v)}/><Row title="Agent updates" description="When an agent reports a task update." checked={notifications.agentUpdates} onChange={v=>toggle("notifications","agentUpdates",v)}/><Row title="Project activity" description="General progress and project updates." checked={notifications.projectActivity} onChange={v=>toggle("notifications","projectActivity",v)}/><Row title="Weekly summary" description="A compact overview of workspace activity." checked={notifications.weeklySummary} onChange={v=>toggle("notifications","weeklySummary",v)}/></div><div className="settings-note">These switches currently change this screen only. System notifications are not connected.</div></>}
        {section==="Privacy & security"&&<><div className="settings-panel-head"><div><label>DATA CONTROLS</label><h2>Privacy & security</h2><p>Review the privacy-related options planned for the desktop app.</p></div><span className="settings-preview-tag">PREVIEW</span></div><div className="settings-group"><h3>Local data preferences</h3><Row title="Keep local activity history" description="Preference preview for keeping recent activity on this device." checked={privacy.localHistory} onChange={v=>toggle("privacy","localHistory",v)}/><Row title="Share anonymous diagnostics" description="Preference preview only; no diagnostic data is sent." checked={privacy.diagnostics} onChange={v=>toggle("privacy","diagnostics",v)}/></div><div className="settings-security-card"><ShieldCheck size={18}/><div><strong>Credential protection</strong><p>Provider credentials remain managed by the existing Python backend. This UI preview does not read, display, or change secrets.</p><small>{backendStatus==="online"?"Python core connected":backendStatus==="checking"?"Checking Python core":"Python core offline"}</small></div></div></>}
        {section==="Workspace"&&<><div className="settings-panel-head"><div><label>WORKSPACE</label><h2>Workspace preferences</h2><p>Information about this local preview environment.</p></div><span className="settings-preview-tag">READ ONLY</span></div><div className="settings-info"><label>WORKSPACE NAME</label><strong>Personal workspace</strong></div><div className="settings-info"><label>DESKTOP SHELL</label><strong>Electron + React</strong></div><div className="settings-info"><label>EXISTING BACKEND</label><strong>Python · {backendStatus==="online"?"connected":backendStatus==="checking"?"checking":"offline"}</strong></div><div className="settings-note">The gradual backend migration is not part of this UI-only step. Existing Python functionality is unchanged.</div></>}
      </section>
    </div>
    <footer className="page-foot"><span>DuoAI Studio · Settings UI preview</span><span>Preferences are local to this screen · no backend writes</span></footer>
  </div>;
}

export default function App() {
  const [query, setQuery] = useState("");
  const [low, setLow] = useState(false);
  const [backendStatus,setBackendStatus]=useState<"checking"|"online"|"offline">("checking");
  const [projectStats,setProjectStats]=useState({projects:0,tasks:0,outputs:0});
  const [projectRecords,setProjectRecords]=useState<any[]>([]);
  const [page, setPage] = useState<"Home" | "Projects" | "Agents" | "Master Control Room" | "Workspace" | "Review Center" | "Settings">("Home");
  const [theme, setTheme] = useState<"light" | "dark">(() => {
    const saved = localStorage.getItem("duoai-theme");
    return saved === "dark" ? "dark" : "light";
  });
  useEffect(() => {
    let active=true;
    const ping=()=>window.duoDesktop.backend.invoke("health").then(()=>{if(active)setBackendStatus("online");}).catch(()=>{if(active)setBackendStatus("offline");});
    ping();
    const timer=window.setInterval(ping,15000);
    return ()=>{active=false;window.clearInterval(timer);};
  }, []);
  useEffect(()=>{
    let active=true;
    const load=()=>window.duoDesktop.backend.invoke("projects.list").then(data=>{
      if(!active)return;
      const projects=data.projects||[];
      setProjectRecords(projects);
      const tasks=projects.reduce((sum:number,p:any)=>sum+(p.tasks?.length||0),0);
      const outputs=projects.reduce((sum:number,p:any)=>sum+(p.tasks||[]).filter((t:any)=>!!t.output).length,0);
      setProjectStats({projects:projects.length,tasks,outputs});
    }).catch(()=>{});
    load();
    const timer=window.setInterval(load,12000);
    return ()=>{active=false;window.clearInterval(timer);};
  },[]);
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem("duoai-theme", theme);
  }, [theme]);
  const visible = updates.filter((row) => row.join(" ").toLowerCase().includes(query.toLowerCase()));
  return <div className={low ? "shell low" : "shell"}>
    <aside className="nav-dock" aria-label="Main navigation">
      <div className="nav-rail">
        <div className="rail-brand" aria-label="DuoAI Studio"><img src="./duo-mark.svg" alt=""/></div>
        <button className={page === "Home" || page === "Projects" || page === "Agents" || page === "Master Control Room" || page === "Workspace" || page === "Review Center" ? "rail-button rail-home active" : "rail-button rail-home"} aria-label="Home" title="Home" onClick={() => { setPage("Home"); setQuery(""); }}>
          <LayoutDashboard size={19}/>
        </button>
        <div className="rail-divider"/>
        <span className="rail-glyph" title="Library · coming later"><BookOpen size={18}/></span>
        <span className="rail-glyph" title="Shared projects · coming later"><FolderKanban size={18}/></span>
        <span className="rail-glyph" title="Connections · coming later"><Workflow size={18}/></span>
        <span className="rail-glyph" title="Activity · coming later"><Activity size={18}/></span>
        <div className="rail-spacer"/>
        <button className={page === "Settings" ? "rail-button active" : "rail-button"} aria-label="Settings" title="Settings" onClick={() => { setPage("Settings"); setQuery(""); }}><Settings2 size={18}/></button>
        <button className="rail-button rail-theme" aria-label={theme === "dark" ? "Switch to light mode" : "Switch to dark mode"} title={theme === "dark" ? "Light mode" : "Dark mode"} onClick={() => setTheme(current => current === "dark" ? "light" : "dark")}>{theme === "dark" ? <Sun size={18}/> : <Moon size={18}/>}</button>
      </div>
      <div className="nav-flyout">
        <div className="flyout-workspace"><span className="workspace-avatar">D</span><span><b>Personal workspace</b><small>Free workspace</small></span><ChevronDown size={14}/></div>
        <div className="flyout-heading"><span>HOME</span><small>WORKSPACE</small></div>
        <nav className="flyout-links" aria-label="Workspace destinations">
          <button className={page === "Home" ? "flyout-link active" : "flyout-link"} onClick={() => { setPage("Home"); setQuery(""); }}><LayoutDashboard size={16}/><span>Dashboard</span></button>
          <button className={page === "Projects" ? "flyout-link active" : "flyout-link"} onClick={() => { setPage("Projects"); setQuery(""); }}><FolderKanban size={16}/><span>Projects</span></button>
          <button className={page === "Agents" ? "flyout-link active" : "flyout-link"} onClick={() => { setPage("Agents"); setQuery(""); }}><Users size={16}/><span>Agents</span></button>
          <button className={page === "Master Control Room" ? "flyout-link active" : "flyout-link"} onClick={() => { setPage("Master Control Room"); setQuery(""); }}><Workflow size={16}/><span>Master Orchestrator</span><small>CORE</small></button>
          <button className={page === "Workspace" ? "flyout-link active" : "flyout-link"} onClick={() => { setPage("Workspace"); setQuery(""); }}><Code2 size={16}/><span>Workspace</span></button>
          <button className={page === "Review Center" ? "flyout-link active" : "flyout-link"} onClick={() => { setPage("Review Center"); setQuery(""); }}><GitPullRequest size={16}/><span>Review Center</span><i className="flyout-count">3</i></button>
        </nav>
        <div className="flyout-subheading">WORK QUEUE</div>
        <button className={page === "Workspace" ? "flyout-link compact active" : "flyout-link compact"} onClick={() => { setPage("Workspace"); setQuery(""); }}><ListChecks size={15}/><span>Tasks</span><small>IN WORKSPACE</small></button>
        <label className="flyout-search"><Search size={15}/><input aria-label="Search current view" placeholder="Search this view..." value={query} onChange={e => setQuery(e.target.value)}/><kbd>/</kbd></label>
        <div className={"flyout-foot "+backendStatus}><span className="connection-dot"/><span>{backendStatus==="online"?"Python core connected":backendStatus==="checking"?"Connecting to Python…":"Python core offline"}</span><small>{backendStatus==="online"?"READY":backendStatus==="checking"?"CHECKING":"OFFLINE"}</small></div>
      </div>
    </aside>
    <main>
      <header className="topbar"><div className="crumb">Overview <i>/</i> <b>{page}</b></div><div className="top-actions"><span className={"bridge "+backendStatus} role="status" aria-live="polite"><i/>{backendStatus==="online"?"Python core connected":backendStatus==="checking"?"Connecting to Python…":"Python core offline"}</span><Button variant="secondary" size="md" label="New project" onClick={() => setPage("Projects")}/><button className="icon-btn" aria-label="Open review centre" title="Open review centre" onClick={()=>setPage("Review Center")}><Bell size={17}/></button><span className="topbar-mark" aria-label="Duo Studio">D</span></div></header>
      {page === "Settings" ? <SettingsScreen query={query} theme={theme} onThemeChange={setTheme} lowEffects={low} onLowEffectsChange={setLow} backendStatus={backendStatus}/> : page === "Projects" ? <ProjectsScreen query={query} onOpenWorkspace={() => { setPage("Workspace"); setQuery(""); }}/> : page === "Agents" ? <AgentsScreen query={query}/> : page === "Master Control Room" ? <MasterControlRoom query={query}/> : page === "Workspace" ? <WorkspaceScreen query={query}/> : page === "Review Center" ? <ReviewCenter query={query}/> : <div className="content editorial-dashboard">
          <section className="dashboard-heading">
            <div>
              <span className="eyebrow"><i/> DUO STUDIO / WORKSPACE OVERVIEW</span>
              <h1>A clearer view of<br/><em>what’s moving.</em></h1>
              <p>Projects, agent roles and review work — brought together in one considered workspace.</p>
            </div>
            <div className="dashboard-heading-side"><span className="sample-pill">SAMPLE WORKSPACE DATA</span><small>Preview metrics remain labelled<br/>{backendStatus==="online"?"Python core connected":"Waiting for Python core"}</small></div>
          </section>

          <section className="dashboard-kpis" aria-label="Workspace metrics">
            <article className="kpi-card"><span>PROJECTS</span><strong>{String(projectStats.projects).padStart(2,"0")}</strong><small><i className="kpi-dot sage"/> Stored locally</small><span className="kpi-index">01</span></article>
            <article className="kpi-card"><span>SAVED TASKS</span><strong>{String(projectStats.tasks).padStart(2,"0")}</strong><small><i className="kpi-dot blue"/> From local projects</small><span className="kpi-index">02</span></article>
            <article className="kpi-card"><span>TASK OUTPUTS</span><strong>{String(projectStats.outputs).padStart(2,"0")}</strong><small><i className="kpi-dot amber"/> Saved worker results</small><span className="kpi-index">03</span></article>
            <article className="kpi-card kpi-progress"><span>OUTPUT RATE</span><strong>{projectStats.tasks?Math.round(projectStats.outputs/projectStats.tasks*100):0}<small>%</small></strong><div className="kpi-track"><i style={{width:(projectStats.tasks?Math.round(projectStats.outputs/projectStats.tasks*100):0)+"%"}}/></div><small>Saved outputs / saved tasks</small><span className="kpi-index">04</span></article>
          </section>

          <section className="dashboard-main-grid">
            <article className="editorial-panel project-board">
              <header className="editorial-panel-head"><div><span className="section-kicker">01 — CURRENT WORK</span><h2>Projects in motion</h2><p>A snapshot of the work currently represented in this preview.</p></div><button onClick={()=>setPage("Projects")}>Browse projects <ArrowUpRight size={15}/></button></header>
              <div className="project-board-list">
                {projectRecords.slice(0,3).map((project,index)=>{const tasks=project.tasks||[];const done=tasks.filter((task:any)=>!!task.output).length;const progress=tasks.length?Math.round(done/tasks.length*100):0;return <button key={project.id} className="project-board-row" onClick={()=>setPage("Projects")}><span className={"project-monogram "+(index===0?"monogram-sage":index===1?"monogram-clay":"monogram-blue")}>{project.name.slice(0,2).toUpperCase()}</span><span className="project-board-copy"><b>{project.name}</b><small>{project.id} <i/> {done} of {tasks.length} tasks with output</small><span className="project-board-track"><i style={{width:progress+"%"}}/></span></span><span className="project-board-value">{progress}%</span><ArrowUpRight size={15}/></button>;})}
                {!projectRecords.length&&<p className="empty">No local projects yet. Create a project to see it here.</p>}
              </div>
              <footer className="editorial-panel-foot"><span><i className="kpi-dot sage"/> Local Python project records</span><span>Updated from the desktop backend</span></footer>
            </article>

            <DashboardThroughput/>
          </section>

          <section className="dashboard-lower-grid">
            <article className="editorial-panel topology-panel">
              <header className="editorial-panel-head"><div><span className="section-kicker">03 — SYSTEM MAP</span><h2>Coordination topology</h2><p>How a request is intended to move through specialist roles.</p></div><button onClick={()=>setPage("Master Control Room")}>Inspect workflow <ArrowUpRight size={15}/></button></header>
              <div className="topology-canvas" role="img" aria-label="Conceptual task routing from the master orchestrator to coding, testing, review and research roles">
                <svg className="topology-lines" viewBox="0 0 600 230" preserveAspectRatio="none" aria-hidden="true"><path d="M300 72 V104 M300 104 H82 V137 M300 104 H218 V137 M300 104 H382 V137 M300 104 H518 V137"/></svg>
                <div className="topology-master"><span className="topology-node-mark">M</span><span><b>Master Orchestrator</b><small>Plan · Prioritise · Delegate</small></span><em>COORDINATOR</em></div>
                <div className="topology-workers">
                  <div className="topology-worker"><span className="worker-symbol sage-symbol">01</span><b>Coding</b><small>Implementation</small></div>
                  <div className="topology-worker"><span className="worker-symbol blue-symbol">02</span><b>Testing</b><small>Verification</small></div>
                  <div className="topology-worker"><span className="worker-symbol clay-symbol">03</span><b>Review</b><small>Quality check</small></div>
                  <div className="topology-worker"><span className="worker-symbol ink-symbol">04</span><b>Research</b><small>Technical context</small></div>
                </div>
              </div>
              <footer className="editorial-panel-foot"><span>Conceptual agent routing</span><span>Not a live neural-network or execution trace</span></footer>
            </article>

            <div className="dashboard-side-stack">
              <DashboardReviewSpotlight onOpen={()=>setPage("Review Center")}/>
              <DashboardProviderSummary/>
            </div>
          </section>

          <DashboardRecentActivity/>
          <footer className="page-foot"><span>DuoAI Studio · Workspace</span><span>Illustrative metrics · Existing Python backend unchanged</span></footer>
        </div>}
    </main>
    <button className="effects" onClick={()=>setLow(v=>!v)}><i className={low ? "on" : ""}/>{low ? "Low effects on" : "Low effects off"}</button>
  </div>;
}
