import { Component, useEffect, useMemo, useRef, useState } from "react";
import type { ErrorInfo, ReactNode } from "react";
import { Button } from "@astryxdesign/core/Button";
import { agents, controlNodes } from "./data/agentCatalog";
import { workspaceProjects, workspaceFiles, workspaceTasks } from "./data/workspacePreview";
import type { ProviderInfo } from "./types/providers";
import type { AppPage } from "./types/app";
import { settingsSections } from "./data/settingsSections";
import { filterReviewRuns, formatRunTimestamp, summarizeReviewRun } from "./utils/review";
import { Activity, Bell, BookOpen, Check, ChevronDown, Copy, Trash2, Code2, FolderKanban, GitPullRequest, LayoutDashboard, Moon, Search, Settings2, ShieldCheck, Sun, Users, Workflow, Bot, BrainCircuit, FlaskConical, Sparkles, ArrowUpRight, CircleDot, GitBranch, Radio, ListChecks, FileCode2, FileText, Folder, ChevronRight, Plus, Play, Terminal, CircleCheck, CircleDashed, GitCommit, RefreshCw, LoaderCircle, LockKeyhole } from "lucide-react";

function readLocalPreference<T extends Record<string, boolean>>(key:string, fallback:T):T {
  try {
    const saved=localStorage.getItem(key);
    if(!saved)return fallback;
    const parsed=JSON.parse(saved);
    if(!parsed||typeof parsed!=="object"||Array.isArray(parsed))return fallback;
    return {...fallback,...Object.fromEntries(Object.entries(parsed).filter(([name,value])=>name in fallback&&typeof value==="boolean"))};
  } catch {
    return fallback;
  }
}






class AppErrorBoundary extends Component<{ children: ReactNode }, { hasError: boolean }> {
  state = { hasError: false };

  static getDerivedStateFromError() {
    return { hasError: true };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error("DuoAI renderer error", error, info);
  }

  render() {
    if (this.state.hasError) {
      return <main className="app-error-boundary" role="alert">
        <h1>DuoAI Studio hit an unexpected error.</h1>
        <p>Your locally saved projects and worker runs have not been deleted.</p>
        <button onClick={() => window.location.reload()}>Reload app</button>
      </main>;
    }
    return this.props.children;
  }
}

function AgentsScreen({ query }: { query: string }) {
  const [filter, setFilter] = useState("All profiles");
  const [selectedId, setSelectedId] = useState("orchestrator");
  const [backendHealth,setBackendHealth] = useState<any>(null);
  const [liveRuns,setLiveRuns] = useState<any[]>([]);
  useEffect(()=>{
    let active=true;
    let inFlight=false;
    const refresh=async()=>{
      if(inFlight)return;
      inFlight=true;
      try{
        const [health,runData]=await Promise.all([
          window.duoDesktop.backend.invoke("health"),
          window.duoDesktop.backend.invoke("runs.list_all")
        ]);
        if(!active)return;
        setBackendHealth(health);
        setLiveRuns(Array.isArray(runData?.runs)?runData.runs:[]);
      }catch{
        if(active){setBackendHealth({ok:false});setLiveRuns([]);}
      }finally{
        inFlight=false;
      }
    };
    void refresh();
    const timer=window.setInterval(()=>{void refresh();},15000);
    return ()=>{active=false;window.clearInterval(timer);};
  },[]);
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
    <section className="agent-flow-note"><span><Workflow size={17}/></span><div><strong>One coordinator. Four specialists.</strong><p>The Orchestrator plans and delegates work to specialist roles. This directory describes those roles; start and monitor actual worker execution in Master Control Room, then inspect task outputs and proposals in Review Center.</p></div></section>
    <footer className="page-foot"><span>DuoAI Studio · Worker directory</span><span>{liveRuns.length} persisted worker runs · Python core {backendHealth?.ok?"connected":"not connected"}</span></footer>
  </div>;
}


function MasterControlRoom({ query }: { query:string }) {
  const [goal,setGoal]=useState("");
  const [projectRoot,setProjectRoot]=useState("");
  const [plannedProjectRoot,setPlannedProjectRoot]=useState("");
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
  const [appliedTaskRoots,setAppliedTaskRoots]=useState<Record<string,boolean>>({});
  const restoreRequest=useRef(0);
  const updateProjectRoot=(value:string)=>{
    setProjectRoot(value);setTestOutput(null);
    if(plan && value.trim()!==plannedProjectRoot){
      setPlan(null);setProjectContext("");setPlannedProjectRoot("");setStatus("Project folder changed. Create a new plan to refresh its project context.");setError("");
    }
  };
  const makePlan=async()=>{
    setBusy("plan");setError("");setStatus("Asking the configured Master provider to plan this work…");setRun(null);setPlan(null);setProjectContext("");setAppliedTaskRoots({});setTestOutput(null);
    try{
      const requestedRoot=projectRoot.trim();
      const data=await window.duoDesktop.backend.invoke("master.plan",{goal,project_root:requestedRoot||undefined});
      const resolvedRoot=data.project_root||requestedRoot;
      setPlan(data.plan);setProjectContext(data.project_context||"");setPlannedProjectRoot(resolvedRoot);
      if(data.project_root)setProjectRoot(data.project_root);
      setStatus("Plan created with bounded, read-only project context.");
    }catch(e){setError((e as Error).message);setStatus("");}finally{setBusy("");}
  };
  const restoreSavedRun=async(runId:string)=>{
    const requestId=++restoreRequest.current;
    if(!runId){setRun(null);setAppliedTaskRoots({});setBusy("");setError("");setStatus("Choose a saved run to restore.");return;}
    setBusy("run");setRun(null);setPlan(null);setProjectContext("");setPlannedProjectRoot("");setAppliedTaskRoots({});setError("");setStatus("Loading saved worker run…");
    try{
      const data=await window.duoDesktop.backend.invoke("runs.get",{run_id:runId});
      if(requestId!==restoreRequest.current)return;
      setRun(data.run);setProjectId(data.run.project_id||"adhoc");
      setStatus("Restored saved run "+runId.slice(0,8)+". Choose the target folder to inspect or apply its proposals.");
    }catch(e){if(requestId===restoreRequest.current){setError((e as Error).message);setStatus("");}}
    finally{if(requestId===restoreRequest.current)setBusy("");}
  };
  const runWorkers=async()=>{
    if(!plan)return;
    setBusy("run");setError("");setStatus("Running isolated worker agents. This may take a few minutes…");
    try{const data=await window.duoDesktop.backend.invoke("master.run",{plan,project_id:projectId,project_context:projectContext});setRun(data.run);const history=await window.duoDesktop.backend.invoke("runs.list_all");setSavedRuns(history.runs||[]);setStatus("Worker run finished. Proposed files remain isolated for review.");}
    catch(e){setError((e as Error).message);setStatus("");}finally{setBusy("");}
  };
  const applyProposal=async(taskId:string)=>{if(!run||!projectRoot.trim())return;if(!window.confirm("Apply this proposal to the selected folder? Existing files will be backed up."))return;setBusy("run");setError("");try{const result=await window.duoDesktop.backend.invoke("proposals.apply",{run_id:run.run_id,task_id:taskId,project_root:projectRoot.trim()});setAppliedTaskRoots(previous=>({...previous,[JSON.stringify([taskId,projectRoot.trim()])]:true}));setStatus("Applied "+result.applied.length+" file(s). Backups: "+result.backup_folder);}catch(e){setError((e as Error).message);}finally{setBusy("");}};
  const rollbackProposal=async(taskId:string)=>{if(!run||!projectRoot.trim())return;if(!window.confirm("Restore the original files from the saved backups?"))return;setBusy("run");setError("");try{const result=await window.duoDesktop.backend.invoke("proposals.rollback",{run_id:run.run_id,task_id:taskId,project_root:projectRoot.trim()});setAppliedTaskRoots(previous=>{const next={...previous};delete next[JSON.stringify([taskId,projectRoot.trim()])];return next;});setStatus("Rolled back "+result.rolled_back.length+" file(s).");}catch(e){setError((e as Error).message);}finally{setBusy("");}};
  const chooseProjectFolder=async()=>{try{const selected=await window.duoDesktop.chooseProjectFolder();if(selected)updateProjectRoot(selected);}catch(e){setError((e as Error).message);}};
  const runChecks=async(command:string)=>{if(!projectRoot.trim()){setError("Enter a project folder first.");return;}if(!window.confirm("Run this test/build command in the selected project? Its configured local test/build scripts will execute."))return;setTestBusy(true);setTestOutput(null);setError("");try{setTestOutput(await window.duoDesktop.backend.invoke("tests.run",{project_root:projectRoot.trim(),command}));}catch(e){setError((e as Error).message);}finally{setTestBusy(false);}};
  const visible=controlNodes.filter(node=>[node.name,node.role,node.description,node.type].join(" ").toLowerCase().includes(query.toLowerCase()));
  const stages=plan?.stages??[];
  useEffect(()=>{Promise.all([window.duoDesktop.backend.invoke("projects.list"),window.duoDesktop.backend.invoke("runs.list_all")]).then(([projectData,runData])=>{setProjects(projectData.projects||[]);setSavedRuns(runData.runs||[]);}).catch(e=>setError((e as Error).message));},[]);
  return <div className="content control-content">
    <section className="welcome control-welcome"><div><label>— MASTER ORCHESTRATION</label><h1>Master Control Room.</h1><p>Plan work with the Python Master Orchestrator, then delegate approved tasks to isolated specialist workers.</p></div><span className="preview">● LIVE BACKEND OPERATIONS</span></section>
    <section className="master-console">
      <div className="master-console-head"><div><span className="section-kicker">01 — NEW EXECUTION</span><h2>What should Duo work on?</h2><p>The Master creates a dependency-aware plan using your configured providers.</p></div><span className="master-console-mark"><BrainCircuit size={21}/></span></div>
      <textarea value={goal} disabled={!!busy} onChange={e=>{setGoal(e.target.value);setPlan(null);setProjectContext("");setPlannedProjectRoot("");setRun(null);setAppliedTaskRoots({});setStatus("");setError("");}} placeholder="Describe the goal, constraints, expected result, and any important context…" rows={4}/>
      <label className="master-path-label">SAVE RUN UNDER PROJECT</label><select className="master-project-select" value={projectId} disabled={!!busy} onChange={e=>setProjectId(e.target.value)}><option value="adhoc">Ad hoc run · no project</option>{projects.map(project=><option key={project.id} value={project.id}>{project.name}</option>)}</select>
      <label className="master-path-label">REOPEN A SAVED RUN <span>PERSISTED LOCALLY</span></label><select className="master-project-select" value={run?.run_id||""} onChange={e=>restoreSavedRun(e.target.value)} disabled={!!busy}><option value="">Choose a previous run…</option>{savedRuns.map(item=><option key={item.run_id} value={item.run_id}>{item.run_id.slice(0,8)} · {item.status} · {(item.goal||"Saved run").slice(0,64)}</option>)}</select>
      <label className="master-path-label">OPTIONAL PROJECT FOLDER <span>READ-ONLY CONTEXT INSPECTION</span></label>
      <input className="master-path-input" value={projectRoot} disabled={!!busy||testBusy} onChange={e=>updateProjectRoot(e.target.value)} placeholder="e.g. /home/user/Projects/my-app"/><button type="button" className="master-path-browse" onClick={chooseProjectFolder} disabled={!!busy||testBusy}>Browse folders…</button>
      <div className="master-console-actions"><small><LockKeyhole size={13}/> Provider keys stay in the OS credential vault</small><button onClick={makePlan} disabled={!!busy||!goal.trim()}>{busy==="plan"?<LoaderCircle size={15} className="spin"/>:<Sparkles size={15}/>} Create plan</button></div>
      {status&&<p className="master-status"><CircleDot size={13}/>{status}</p>}
      {error&&<p className="master-error">{error}</p>}
    </section>
    {plan&&<section className="master-plan-panel">
      <header className="editorial-panel-head"><div><span className="section-kicker">02 — VALIDATED PLAN</span><h2>Execution plan</h2><p>{plan.tasks.length} tasks · {stages.length} dependency stages · Master: {plan.master_provider}</p></div><button onClick={runWorkers} disabled={!!busy}>{busy==="run"?<LoaderCircle size={14} className="spin"/>:<Play size={14}/>} Run workers</button></header>
      <div className="master-stage-list">{stages.map((stage:string[],index:number)=><div className="master-stage" key={index}><span className="master-stage-label">STAGE {String(index+1).padStart(2,"0")}</span><div>{stage.map((id:string)=>{const task=plan.tasks.find((item:any)=>item.id===id);return task?<article className="master-task-card" key={id}><div><span className={"master-role-icon "+task.role}>{task.role==="coding"?<Code2 size={15}/>:task.role==="testing"?<FlaskConical size={15}/>:task.role==="review"?<ShieldCheck size={15}/>:<BookOpen size={15}/>}</span><span><b>{task.title}</b><small>{task.role} · {task.provider}</small></span></div><p>{task.instructions}</p><small className="master-criteria">ACCEPTANCE · {task.acceptance_criteria.join(" · ")}</small></article>:null;})}</div></div>)}</div>
      <p className="master-safety-note"><ShieldCheck size={14}/> Worker agents produce proposed files in isolated workspaces. They do not run commands or modify your selected source project.</p>
    </section>}
    {run&&<section className="master-run-panel"><header><div><span className="section-kicker">03 — WORKER RESULTS</span><h2>{run.status==="completed"?"Run complete":run.status==="finished_with_errors"?"Run finished with errors":run.status==="interrupted"?"Run interrupted":"Run results"}</h2><p>{(run.goal||"Saved worker run").slice(0,120)} · Master: {run.master_provider||"unknown"}{typeof run.duration_ms==="number"?" · "+(run.duration_ms/1000).toFixed(1)+"s total":""}</p></div><span className="master-run-id">{run.run_id.slice(0,8)}</span></header><div className="master-run-metrics"><article><b>{run.completed}</b><small>Completed</small></article><article><b>{run.failed}</b><small>Failed</small></article><article><b>{run.blocked}</b><small>Blocked</small></article></div>{run.results.map((item:any)=><article className="master-result" key={item.task_id}><div><b>{item.task_id}</b><span className={"master-result-status "+item.status}>{item.status}</span></div><small>{item.role} · {item.provider}{typeof item.duration_ms==="number"?" · "+(item.duration_ms/1000).toFixed(1)+"s":""}</small>{item.error&&<p>{item.error}</p>}{item.artifacts?.length>0&&<><p>Proposed files: {item.artifacts.join(", ")}</p>{projectRoot.trim()&&(appliedTaskRoots[JSON.stringify([item.task_id,projectRoot.trim()])]===true?<button onClick={()=>rollbackProposal(item.task_id)} disabled={!!busy}>Roll back applied files</button>:<button onClick={()=>applyProposal(item.task_id)} disabled={!!busy}>Review & apply proposal</button>)}</>}<details><summary>View worker output</summary><pre>{item.output||item.error||"No output."}</pre></details></article>)}<div className="master-console-actions"><button onClick={()=>runChecks("pytest")} disabled={testBusy||!projectRoot.trim()}>Run Python tests</button><button onClick={()=>runChecks("npm-build")} disabled={testBusy||!projectRoot.trim()}>Run npm build</button></div>{testOutput&&<article className="master-result"><b>{testOutput.command} · {testOutput.passed?"passed":"failed"}</b><pre>{testOutput.output||"No output."}</pre></article>}<p className="master-safety-note"><ShieldCheck size={14}/> Workers never run shell commands. Tests are explicit user actions, fixed commands, 180-second timeout. Applying proposals requires confirmation and preserves backups.</p></section>}
    <section className="control-layout">
      <section className="control-map-panel"><div className="control-panel-head"><div><label>WORKER DIRECTORY</label><h2>Specialist roles</h2></div><span className="map-legend"><i/> Python worker system</span></div><div className="workflow-workers master-workers">{visible.filter(node=>node.id!=="orchestrator").map(node=>{const Icon=node.icon;return <article className="workflow-node worker" key={node.id}><span className={"workflow-node-icon "+node.color}><Icon size={18}/></span><span className="workflow-node-copy"><small>{node.type.toUpperCase()}</small><strong>{node.name}</strong><em>{node.role}</em></span></article>;})}</div><div className="workflow-footnote"><Radio size={14}/> Worker definitions are live in the Python core; these are role summaries.</div></section>
      <aside className="control-detail"><div className="control-detail-head"><span>EXECUTION GUARANTEES</span><span className="control-preview-tag">SAFE MODE</span></div><div className="control-detail-icon green"><ShieldCheck size={23}/></div><h2>Review before apply.</h2><p className="control-detail-description">Coding agents save proposals to a dedicated run workspace. Testing and review agents report findings but do not execute project code.</p><div className="control-detail-section"><h3><Check size={14}/> Protected boundaries</h3>{["No shell commands from workers","No direct source-project writes","Proposed artifacts stay isolated","Dependency failures block downstream tasks"].map(item=><span className="control-data-chip" key={item}>{item}</span>)}</div></aside>
    </section>
    <footer className="page-foot"><span>DuoAI Studio · Python Master Orchestrator</span><span>Live planning and isolated worker execution</span></footer>
  </div>;
}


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
  const liveRequestRef=useRef(0);
  const chooseLiveFolder=async()=>{try{const selected=await window.duoDesktop.chooseProjectFolder();if(selected)setLiveRoot(selected);}catch(e){setLiveError((e as Error).message);}};
  const connectLive = async () => {
    const request=++liveRequestRef.current;
    setLiveBusy(true);setLiveError("");setLiveFiles([]);setLiveSelected("");setLiveContent("");setLiveTruncated(false);
    try {
      const data=await window.duoDesktop.backend.invoke("workspace.inspect",{project_root:liveRoot.trim()});
      if(request!==liveRequestRef.current)return;
      setLiveRoot(data.root);setLiveFiles(data.files||[]);setLiveTruncated(!!data.truncated);setLiveSelected("");setLiveContent("");
    } catch(e) {
      if(request===liveRequestRef.current)setLiveError((e as Error).message);
    } finally {
      if(request===liveRequestRef.current)setLiveBusy(false);
    }
  };
  const openLiveFile = async (path:string) => {
    const request=++liveRequestRef.current;
    setLiveBusy(true);setLiveSelected(path);setLiveContent("");setLiveError("");
    try {
      const data=await window.duoDesktop.backend.invoke("workspace.read",{project_root:liveRoot,path});
      if(request===liveRequestRef.current)setLiveContent(data.content);
    } catch(e) {
      if(request===liveRequestRef.current){setLiveContent("");setLiveError((e as Error).message);}
    } finally {
      if(request===liveRequestRef.current)setLiveBusy(false);
    }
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


function ReviewCenter({ query }: { query: string }) {
  const [runs,setRuns]=useState<any[]>([]);
  const [selectedRunId,setSelectedRunId]=useState("");
  const [filter,setFilter]=useState("All roles");
  const [runStatus,setRunStatus]=useState("All statuses");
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
  const visibleRuns = filterReviewRuns(runs, query, runStatus);
  const selectedSummary = visibleRuns.find((run:any)=>run.run_id===selectedRunId) ?? visibleRuns[0];
  const [detailRun,setDetailRun]=useState<any>(null);
  const [detailLoading,setDetailLoading]=useState(false);
  useEffect(()=>{
    const runId=selectedSummary?.run_id;
    if(!runId){setDetailRun(null);setDetailLoading(false);setError("");return;}
    let active=true;
    setDetailRun(null);setDetailLoading(true);setError("");
    window.duoDesktop.backend.invoke("runs.get",{run_id:runId})
      .then(data=>{if(active)setDetailRun(data.run);})
      .catch(e=>{if(active)setError((e as Error).message);})
      .finally(()=>{if(active)setDetailLoading(false);});
    return ()=>{active=false;};
  },[selectedSummary?.run_id]);
  const selectedRun = detailRun?.run_id===selectedSummary?.run_id ? detailRun : selectedSummary;
  const runSummary = summarizeReviewRun(selectedRun);
  const normalizedQuery=query.trim().toLowerCase();
  const results=(selectedRun?.results||[]).filter((item:any)=>
    (filter==="All roles"||item.role===filter.toLowerCase())&&
    [item.task_id,item.role,item.provider,item.status,item.output,item.error,(item.artifacts||[]).join(" ")].join(" ").toLowerCase().includes(normalizedQuery)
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
    {error&&<p className="master-error" role="alert">{error}</p>}
    {loading&&runs.length===0?<p className="live-runs-empty" role="status" aria-live="polite">Loading persisted agent runs…</p>:!runs.length?<section className="review-detail review-no-selection"><GitPullRequest size={26}/><strong>No agent runs yet</strong><span>Create a plan and run coding, testing and review agents in Master Control Room.</span></section>:
    <div className="review-layout">
      <section className="review-queue">
        <div className="review-section-head"><div><label>PERSISTED RUNS</label><h2>Execution history <span>{visibleRuns.length}/{runs.length}</span></h2></div><select className="master-project-select" aria-label="Filter runs by status" value={runStatus} onChange={event=>setRunStatus(event.target.value)}><option>All statuses</option><option>running</option><option>completed</option><option>finished_with_errors</option><option>interrupted</option></select></div>
        {visibleRuns.map(run=><button key={run.run_id} className={selectedRun?.run_id===run.run_id?"review-proposal selected":"review-proposal"} onClick={()=>setSelectedRunId(run.run_id)}>
          <span className="review-proposal-icon"><GitCommit size={17}/></span><span className="review-proposal-copy"><strong>Run {run.run_id.slice(0,8)}</strong><small>{run.project_id==="adhoc"?"Ad hoc":("Project "+run.project_id)} · {run.status}</small><em><Bot size={12}/>{run.completed||0}/{run.task_count??(run.results||[]).length} completed</em><em>{formatRunTimestamp(run.created_at)}</em></span>
        </button>)}
        {!visibleRuns.length&&<p className="review-empty">No saved runs match this search.</p>}
      </section>
      <section className="review-detail">
        {selectedRun&&<>
          <div className="review-detail-top"><div><span className="review-project-label">PERSISTED WORKER RUN</span><h2>Run {selectedRun.run_id.slice(0,12)}</h2><p><FolderKanban size={13}/>{selectedRun.project_id==="adhoc"?"Ad hoc workspace":"Project "+selectedRun.project_id}<span>·</span><CircleDot size={13}/>{selectedRun.status}<span>·</span>{formatRunTimestamp(selectedRun.created_at)}</p></div></div>
          <div className="review-change-stats"><span><Code2 size={14}/>{runSummary.coding} coding tasks</span><span><FlaskConical size={14}/>{runSummary.testing} testing tasks</span><span><ShieldCheck size={14}/>{runSummary.review} review tasks</span><span><FileCode2 size={14}/>{runSummary.artifacts} proposal files</span><span>{runSummary.failed} failed · {runSummary.blocked} blocked</span></div>
          <div className="review-tabs" role="group" aria-label="Filter worker results by role">{["All roles","Coding","Testing","Review","Research"].map(item=><button key={item} className={filter===item?"active":""} aria-pressed={filter===item} onClick={()=>setFilter(item)}>{item}</button>)}</div>
          <div className="review-diff-list">
            <p className="review-summary-note" aria-live="polite">{results.length} matching worker {results.length===1?"result":"results"}</p>
            {detailLoading&&<p className="live-runs-empty" role="status">Loading full worker output…</p>}
            {!detailLoading&&selectedSummary&&detailRun?.run_id!==selectedSummary.run_id&&<p className="review-empty">Full worker details are unavailable. Refresh the run history and try again.</p>}
            {!detailLoading&&detailRun?.run_id===selectedSummary?.run_id&&results.map((item:any,index:number)=><article className="review-diff-file" key={String(item.task_id||"worker-task")+":"+index}>
              <div><FileCode2 size={14}/><strong>{item.title||item.task_id}</strong><span>{item.role} · {item.provider} · {item.status}{selectedRun.attempts?.[item.task_id]>1?" · "+selectedRun.attempts[item.task_id]+" attempts":""}</span></div>
              {item.error&&<p className="master-error">{item.error}</p>}
              <pre>{item.output||"No worker output."}</pre>
              {item.artifacts?.length>0&&<p>Saved proposal files: {item.artifacts.join(", ")}</p>}
            </article>)}
            {!detailLoading&&detailRun?.run_id===selectedSummary?.run_id&&!results.length&&<p className="review-empty">No results for this role or search.</p>}
          </div>
          <div className="review-safety-note"><span><ShieldCheck size={17}/></span><div><strong>Human approval remains explicit.</strong><p>These are actual persisted worker reports. Coding artifacts remain isolated until you inspect and apply them in Master Control Room; application creates backups and supports rollback.</p></div></div>
        </>}
        {!selectedRun&&<div className="review-detail review-no-selection"><GitPullRequest size={24}/><strong>No matching run selected</strong><span>Change the search or status filter to see persisted runs.</span></div>}
      </section>
    </div>}
    <footer className="page-foot"><span>DuoAI Studio · Live review workspace</span><span>Real saved worker output · No sample approvals</span></footer>
  </div>;
}

function ProjectsScreen({ query, onOpenWorkspace }: { query:string; onOpenWorkspace:()=>void }) {
  const [projects,setProjects]=useState<any[]>([]);
  const [selectedId,setSelectedId]=useState<string|null>(null);
  const [newName,setNewName]=useState("");
  const [editName,setEditName]=useState("");
  const [editPrompt,setEditPrompt]=useState("");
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
  const duplicate=async()=>{
    if(!selected||busy)return;
    setBusy(true);setError("");
    try{
      const data=await window.duoDesktop.backend.invoke("projects.duplicate",{project_id:selected.id});
      setProjects(old=>[...old,data.project].sort((x,y)=>x.name.localeCompare(y.name)));
      setSelectedId(data.project.id);
    }catch(e){setError((e as Error).message);}finally{setBusy(false);}
  };
  const remove=async()=>{
    if(!selected||busy)return;
    if(!window.confirm("Delete this local project record? Saved worker runs and workspace files will be preserved."))return;
    setBusy(true);setError("");
    try{
      await window.duoDesktop.backend.invoke("projects.delete",{project_id:selected.id});
      setProjects(old=>old.filter(item=>item.id!==selected.id));
      setSelectedId(current=>current===selected.id?(projects.find(item=>item.id!==selected.id)?.id??null):current);
    }catch(e){setError((e as Error).message);}finally{setBusy(false);}
  };
  const visible=projects.filter(project=>(project.name+" "+(project.prompt||"")).toLowerCase().includes(query.toLowerCase()));
  const selected=visible.find(project=>project.id===selectedId)??visible[0];
  useEffect(()=>{
    setEditName(selected?.name??"");
    setEditPrompt(selected?.prompt??"");
  },[selected?.id]);
  const saveProject=async()=>{
    if(!selected||busy)return;
    if(!editName.trim()){setError("Project name cannot be empty.");return;}
    setBusy(true);setError("");
    try{
      const data=await window.duoDesktop.backend.invoke("projects.update",{project:{id:selected.id,name:editName.trim(),prompt:editPrompt}});
      setProjects(old=>old.map(item=>item.id===selected.id?data.project:item).sort((x,y)=>x.name.localeCompare(y.name)));
      setSelectedId(data.project.id);
    }catch(e){setError((e as Error).message);}finally{setBusy(false);}
  };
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
        <label className="project-inspector-section" htmlFor="project-edit-name">PROJECT NAME</label>
        <input id="project-edit-name" className="master-path-input" maxLength={100} value={editName} onChange={event=>setEditName(event.target.value)} />
        <label className="project-inspector-section" htmlFor="project-edit-brief">PROJECT BRIEF</label>
        <textarea id="project-edit-brief" className="master-path-input" rows={4} maxLength={12000} value={editPrompt} onChange={event=>setEditPrompt(event.target.value)} placeholder="Describe the project and its goals…" />
        <button className="project-open-workspace" onClick={saveProject} disabled={busy||!editName.trim()}>Save project details</button>
        <div className="project-inspector-status"><span className="project-status in-progress">{(selected.tasks||[]).length?"Active":"New"}</span><small>{(selected.log||[]).length} saved result entries</small></div>
        <div className="project-inspector-progress"><div><span>Tasks with output</span><b>{(selected.tasks||[]).length?Math.round((selected.tasks||[]).filter((t:any)=>!!t.output).length/selected.tasks.length*100):0}%</b></div><i><span style={{width:((selected.tasks||[]).length?Math.round((selected.tasks||[]).filter((t:any)=>!!t.output).length/selected.tasks.length*100):0)+"%"}}/></i></div>
        <div className="project-inspector-section"><label>PROJECT ID</label><strong>{selected.id}</strong></div>
        <div className="project-inspector-section"><label>SAVED TASKS</label><strong>{(selected.tasks||[]).length}</strong></div>
        <div className="project-inspector-section"><label>LOCAL STORAGE</label><strong>~/.duoai/projects</strong></div>
        <button className="project-open-workspace" onClick={onOpenWorkspace}>Open workspace <ArrowUpRight size={15}/></button>
        <div className="project-action-stack">
          <button className="project-open-workspace" onClick={duplicate} disabled={busy}><Copy size={14}/> Duplicate project</button>
          <button className="project-open-workspace" onClick={remove} disabled={busy}><Trash2 size={14}/> Delete project record</button>
        </div>
        <small className="project-inspector-note">Project name and brief are saved to your local Python workspace. Workspace source files remain read-only here.</small>
      </aside>:<aside className="project-inspector project-inspector-empty">Select a project to see its overview.</aside>}
    </div>
    <footer className="page-foot"><span>DuoAI Studio · Local project directory</span><span>Project records from the existing Python core</span></footer>
  </div>;
}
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
  const counts=days.map(day=>runs.reduce((sum,run)=>sum+(run.results||[]).filter((item:any)=>item.status==="completed"&&(item.completed_at||run.created_at)&&new Date((item.completed_at||run.created_at)*1000).toDateString()===day.toDateString()).length,0));
  const total=counts.reduce((sum,value)=>sum+value,0);
  const max=Math.max(1,...counts);
  return <article className="editorial-panel throughput-panel">
    <header className="editorial-panel-head"><div><span className="section-kicker">02 — DELIVERY RHYTHM</span><h2>Task throughput</h2><p>Worker tasks grouped by their completion day over the last seven days.</p></div><span className="chart-period">7 DAYS</span></header>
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
  const entries=runs.flatMap(run=>(run.results||[]).map((item:any)=>({...item,run_id:run.run_id,created_at:item.completed_at||run.created_at})))
    .sort((a,b)=>(b.created_at||0)-(a.created_at||0)).slice(0,4);
  return <section className="editorial-panel activity-panel">
    <header className="editorial-panel-head"><div><span className="section-kicker">06 — RECENT SIGNAL</span><h2>Worker activity</h2><p>Latest persisted results from local agent runs.</p></div><span className="sample-pill">LOCAL HISTORY</span></header>
    <div className="editorial-activity-list" aria-live="polite" aria-relevant="additions text">
      {entries.map(item=><div className="editorial-activity-row" key={item.run_id+":"+item.task_id}><span className="activity-monogram">{String(item.role||"W").slice(0,2).toUpperCase()}</span><span className="activity-copy"><b>{item.task_id} · {item.role}</b><small>Run {String(item.run_id).slice(0,8)} · {item.created_at?new Date(item.created_at*1000).toLocaleString():"Legacy run"}</small></span><em className={"worker-status-"+String(item.status||"unknown").replace(/[^a-z-]/g,"")}>{item.status}</em><span className="activity-age">{item.status==="completed"?"DONE":item.status==="failed"?"FAILED":"UPDATE"}</span></div>)}
      {!entries.length&&<p className="empty">{loading?"Loading local worker history…":error||"No worker activity yet. Run a task in Master Control Room to see it here."}</p>}
    </div>
  </section>;
}

function SharedMemorySettings() {
  const [memory, setMemory] = useState("");
  const [savedMemory, setSavedMemory] = useState("");
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [status, setStatus] = useState("");
  useEffect(() => {
    let active = true;
    window.duoDesktop.backend.invoke("memory.get")
      .then(data => {
        if (!active) return;
        setMemory(data.memory || "");
        setSavedMemory(data.memory || "");
      })
      .catch(e => { if (active) setError((e as Error).message); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, []);
  const reload = async () => {
    if (memory !== savedMemory && !window.confirm("Discard unsaved edits and reload shared memory from disk?")) return;
    setLoading(true); setError(""); setStatus("");
    try {
      const data = await window.duoDesktop.backend.invoke("memory.get");
      setMemory(data.memory || "");
      setSavedMemory(data.memory || "");
      setStatus("Shared memory reloaded from local storage.");
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setLoading(false);
    }
  };
  const save = async () => {
    if (busy || loading) return;
    setBusy(true); setError(""); setStatus("");
    try {
      const data = await window.duoDesktop.backend.invoke("memory.save", { memory });
      setMemory(data.memory || "");
      setSavedMemory(data.memory || "");
      setStatus("Shared memory saved locally.");
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };
  return <div className="settings-memory">
    <div className="settings-panel-head"><div><label>USER-APPROVED CONTEXT</label><h2>Shared memory</h2><p>Review the notes the Python core includes in AI conversations.</p></div><span className="settings-preview-tag">LOCAL FILE</span></div>
    <div className="settings-memory-note" id="shared-memory-help"><BrainCircuit size={17}/><span>Only save details you want DuoAI to reuse. This file stays in your local ~/.duoai folder.</span></div>
    <textarea aria-label="Shared memory contents" aria-describedby="shared-memory-help shared-memory-count" value={memory} onChange={event => setMemory(event.target.value)} maxLength={100000} rows={16} disabled={loading || busy} placeholder="Add user-approved project context and preferences…"/>
    <div className="settings-memory-footer" id="shared-memory-count"><span className={memory.length > 90000 ? "near-limit" : ""}>{memory.length.toLocaleString()} / 100,000 characters</span><span>{memory === savedMemory ? "All changes saved" : "Unsaved changes"}</span></div>
    {error && <p className="settings-memory-error" role="alert">{error}</p>}
    {status && <p className="settings-memory-status" role="status">{status}</p>}
    <div className="settings-memory-actions">
      <button className="project-open-workspace" onClick={reload} disabled={loading || busy}><RefreshCw size={14}/> Reload from disk</button>
      <button className="project-open-workspace" onClick={save} disabled={loading || busy || memory === savedMemory}>{loading ? "Loading memory…" : busy ? "Saving…" : "Save shared memory"}</button>
      <button className="project-open-workspace" onClick={() => { setMemory(savedMemory); setStatus("Unsaved edits discarded."); setError(""); }} disabled={loading || busy || memory === savedMemory}>Discard edits</button>
    </div>
  </div>;
}

function SettingsScreen({ query, theme, onThemeChange, lowEffects, onLowEffectsChange, backendStatus }: { query:string; theme:"light"|"dark"; onThemeChange:(value:"light"|"dark")=>void; lowEffects:boolean; onLowEffectsChange:(value:boolean)=>void; backendStatus:"checking"|"online"|"offline" }) {
  const [section,setSection]=useState("Appearance");
  const [notifications,setNotifications]=useState(()=>readLocalPreference("duoai-notifications",{reviews:true,agentUpdates:true,projectActivity:false,weeklySummary:true}));
  const [privacy,setPrivacy]=useState(()=>readLocalPreference("duoai-privacy",{localHistory:true,diagnostics:false}));
  useEffect(()=>{localStorage.setItem("duoai-notifications",JSON.stringify(notifications));},[notifications]);
  useEffect(()=>{localStorage.setItem("duoai-privacy",JSON.stringify(privacy));},[privacy]);
  const sections = settingsSections;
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
        {section==="Notifications"&&<><div className="settings-panel-head"><div><label>UPDATES</label><h2>Notifications</h2><p>Choose which preview notifications you would like to see.</p></div><span className="settings-preview-tag">LOCAL ONLY</span></div><div className="settings-group"><h3>Activity notifications</h3><Row title="Review requests" description="When a proposal is ready for your review." checked={notifications.reviews} onChange={v=>toggle("notifications","reviews",v)}/><Row title="Agent updates" description="When an agent reports a task update." checked={notifications.agentUpdates} onChange={v=>toggle("notifications","agentUpdates",v)}/><Row title="Project activity" description="General progress and project updates." checked={notifications.projectActivity} onChange={v=>toggle("notifications","projectActivity",v)}/><Row title="Weekly summary" description="A compact overview of workspace activity." checked={notifications.weeklySummary} onChange={v=>toggle("notifications","weeklySummary",v)}/></div><div className="settings-note">These preferences are saved on this device. System notifications are not connected yet.</div></>}
        {section==="Privacy & security"&&<><div className="settings-panel-head"><div><label>DATA CONTROLS</label><h2>Privacy & security</h2><p>Review the privacy-related options planned for the desktop app.</p></div><span className="settings-preview-tag">PREVIEW</span></div><div className="settings-group"><h3>Local data preferences</h3><Row title="Keep local activity history" description="Preference preview for keeping recent activity on this device." checked={privacy.localHistory} onChange={v=>toggle("privacy","localHistory",v)}/><Row title="Share anonymous diagnostics" description="Preference preview only; no diagnostic data is sent." checked={privacy.diagnostics} onChange={v=>toggle("privacy","diagnostics",v)}/></div><div className="settings-security-card"><ShieldCheck size={18}/><div><strong>Credential protection</strong><p>Provider credentials remain managed by the existing Python backend. This UI preview does not read, display, or change secrets.</p><small>{backendStatus==="online"?"Python core connected":backendStatus==="checking"?"Checking Python core":"Python core offline"}</small></div></div></>}
        {section==="Shared memory"&&<SharedMemorySettings/>}
        {section==="Workspace"&&<><div className="settings-panel-head"><div><label>WORKSPACE</label><h2>Workspace preferences</h2><p>Information about this local preview environment.</p></div><span className="settings-preview-tag">READ ONLY</span></div><div className="settings-info"><label>WORKSPACE NAME</label><strong>Personal workspace</strong></div><div className="settings-info"><label>DESKTOP SHELL</label><strong>Electron + React</strong></div><div className="settings-info"><label>EXISTING BACKEND</label><strong>Python · {backendStatus==="online"?"connected":backendStatus==="checking"?"checking":"offline"}</strong></div><div className="settings-note">The gradual backend migration is not part of this UI-only step. Existing Python functionality is unchanged.</div></>}
      </section>
    </div>
    <footer className="page-foot"><span>DuoAI Studio · Settings UI preview</span><span>Preferences are local to this screen · no backend writes</span></footer>
  </div>;
}

export default function App() {
  const [query, setQuery] = useState("");
  const searchInputRef = useRef<HTMLInputElement>(null);
  const [low, setLow] = useState(() => localStorage.getItem("duoai-low-effects") === "true");
  const [backendStatus,setBackendStatus]=useState<"checking"|"online"|"offline">("checking");
  const [projectStats,setProjectStats]=useState({projects:0,tasks:0,outputs:0});
  const [projectRecords,setProjectRecords]=useState<any[]>([]);
  const [page, setPage] = useState<AppPage>("Home");
  const [theme, setTheme] = useState<"light" | "dark">(() => {
    const saved = localStorage.getItem("duoai-theme");
    return saved === "dark" ? "dark" : "light";
  });
  useEffect(() => {
    const handleSearchShortcut = (event: KeyboardEvent) => {
      const target = event.target as HTMLElement | null;
      const isTyping = !!target && (target.isContentEditable || ["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName));
      if (event.key === "/" && !isTyping && !event.metaKey && !event.ctrlKey && !event.altKey) {
        event.preventDefault();
        searchInputRef.current?.focus();
      } else if (event.key === "Escape" && target === searchInputRef.current) {
        setQuery("");
        searchInputRef.current?.blur();
      }
    };
    window.addEventListener("keydown", handleSearchShortcut);
    return () => window.removeEventListener("keydown", handleSearchShortcut);
  }, []);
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
  useEffect(() => {
    localStorage.setItem("duoai-low-effects", String(low));
  }, [low]);
  return <AppErrorBoundary><div className={low ? "shell low" : "shell"}>
    <a className="skip-link" href="#main-content">Skip to main content</a>
    <aside className="nav-dock" aria-label="Main navigation">
      <div className="nav-rail">
        <div className="rail-brand" aria-label="DuoAI Studio"><img src="./duo-mark.svg" alt=""/></div>
        <button className={page === "Home" || page === "Projects" || page === "Agents" || page === "Master Control Room" || page === "Workspace" || page === "Review Center" ? "rail-button rail-home active" : "rail-button rail-home"} aria-label="Home" aria-current={page !== "Settings" ? "page" : undefined} title="Home" onClick={() => { setPage("Home"); setQuery(""); }}>
          <LayoutDashboard size={19}/>
        </button>
        <div className="rail-divider"/>
        <span className="rail-glyph" title="Library · coming later"><BookOpen size={18}/></span>
        <span className="rail-glyph" title="Shared projects · coming later"><FolderKanban size={18}/></span>
        <span className="rail-glyph" title="Connections · coming later"><Workflow size={18}/></span>
        <span className="rail-glyph" title="Activity · coming later"><Activity size={18}/></span>
        <div className="rail-spacer"/>
        <button className={page === "Settings" ? "rail-button active" : "rail-button"} aria-current={page === "Settings" ? "page" : undefined} aria-label="Settings" title="Settings" onClick={() => { setPage("Settings"); setQuery(""); }}><Settings2 size={18}/></button>
        <button className="rail-button rail-theme" aria-label={theme === "dark" ? "Switch to light mode" : "Switch to dark mode"} title={theme === "dark" ? "Light mode" : "Dark mode"} onClick={() => setTheme(current => current === "dark" ? "light" : "dark")}>{theme === "dark" ? <Sun size={18}/> : <Moon size={18}/>}</button>
      </div>
      <div className="nav-flyout">
        <div className="flyout-workspace"><span className="workspace-avatar">D</span><span><b>Personal workspace</b><small>Free workspace</small></span><ChevronDown size={14}/></div>
        <div className="flyout-heading"><span>HOME</span><small>WORKSPACE</small></div>
        <nav className="flyout-links" aria-label="Workspace destinations">
          <button className={page === "Home" ? "flyout-link active" : "flyout-link"} aria-current={page === "Home" ? "page" : undefined} onClick={() => { setPage("Home"); setQuery(""); }}><LayoutDashboard size={16}/><span>Dashboard</span></button>
          <button className={page === "Projects" ? "flyout-link active" : "flyout-link"} aria-current={page === "Projects" ? "page" : undefined} onClick={() => { setPage("Projects"); setQuery(""); }}><FolderKanban size={16}/><span>Projects</span></button>
          <button className={page === "Agents" ? "flyout-link active" : "flyout-link"} aria-current={page === "Agents" ? "page" : undefined} onClick={() => { setPage("Agents"); setQuery(""); }}><Users size={16}/><span>Agents</span></button>
          <button className={page === "Master Control Room" ? "flyout-link active" : "flyout-link"} aria-current={page === "Master Control Room" ? "page" : undefined} onClick={() => { setPage("Master Control Room"); setQuery(""); }}><Workflow size={16}/><span>Master Orchestrator</span><small>CORE</small></button>
          <button className={page === "Workspace" ? "flyout-link active" : "flyout-link"} aria-current={page === "Workspace" ? "page" : undefined} onClick={() => { setPage("Workspace"); setQuery(""); }}><Code2 size={16}/><span>Workspace</span></button>
          <button className={page === "Review Center" ? "flyout-link active" : "flyout-link"} aria-current={page === "Review Center" ? "page" : undefined} onClick={() => { setPage("Review Center"); setQuery(""); }}><GitPullRequest size={16}/><span>Review Center</span><i className="flyout-count">3</i></button>
        </nav>
        <div className="flyout-subheading">WORK QUEUE</div>
        <button className={page === "Workspace" ? "flyout-link compact active" : "flyout-link compact"} onClick={() => { setPage("Workspace"); setQuery(""); }}><ListChecks size={15}/><span>Tasks</span><small>IN WORKSPACE</small></button>
        <label className="flyout-search"><Search size={15}/><input ref={searchInputRef} aria-label="Search current view (press / to focus, Escape to clear)" placeholder="Search this view..." value={query} onChange={e => setQuery(e.target.value)}/><kbd>/</kbd></label>
        <div className={"flyout-foot "+backendStatus}><span className="connection-dot"/><span>{backendStatus==="online"?"Python core connected":backendStatus==="checking"?"Connecting to Python…":"Python core offline"}</span><small>{backendStatus==="online"?"READY":backendStatus==="checking"?"CHECKING":"OFFLINE"}</small></div>
      </div>
    </aside>
    <main id="main-content" tabIndex={-1} aria-busy={backendStatus === "checking"}>
      <header className="topbar"><div className="crumb" aria-live="polite" aria-atomic="true">Overview <i>/</i> <b>{page}</b></div><div className="top-actions"><span className={"bridge "+backendStatus} role="status" aria-live="polite"><i/>{backendStatus==="online"?"Python core connected":backendStatus==="checking"?"Connecting to Python…":"Python core offline"}</span><Button variant="secondary" size="md" label="New project" onClick={() => setPage("Projects")}/><button className="icon-btn" aria-label="Open review centre" title="Open review centre" onClick={()=>setPage("Review Center")}><Bell size={17}/></button><span className="topbar-mark" aria-label="Duo Studio">D</span></div></header>
      {page === "Settings" ? <SettingsScreen query={query} theme={theme} onThemeChange={setTheme} lowEffects={low} onLowEffectsChange={setLow} backendStatus={backendStatus}/> : page === "Projects" ? <ProjectsScreen query={query} onOpenWorkspace={() => { setPage("Workspace"); setQuery(""); }}/> : page === "Agents" ? <AgentsScreen query={query}/> : page === "Master Control Room" ? <MasterControlRoom query={query}/> : page === "Workspace" ? <WorkspaceScreen query={query}/> : page === "Review Center" ? <ReviewCenter query={query}/> : <div className="content editorial-dashboard">
          <section className="dashboard-heading">
            <div>
              <span className="eyebrow"><i/> DUO STUDIO / WORKSPACE OVERVIEW</span>
              <h1>A clearer view of<br/><em>what’s moving.</em></h1>
              <p>Projects, agent roles and review work — brought together in one considered workspace.</p>
            </div>
            <div className="dashboard-heading-side"><span className="sample-pill">LOCAL WORKSPACE DATA</span><small>Preview metrics remain labelled<br/>{backendStatus==="online"?"Python core connected":"Waiting for Python core"}</small></div>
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
          <footer className="page-foot"><span>DuoAI Studio · Workspace</span><span>Project records and worker activity · Stored locally</span></footer>
        </div>}
    </main>
    <button className="effects" aria-label={low ? "Disable reduced visual effects" : "Enable reduced visual effects"} aria-pressed={low} onClick={()=>setLow(v=>!v)}><i className={low ? "on" : ""}/>{low ? "Low effects on" : "Low effects off"}</button>
  </div></AppErrorBoundary>;
}
