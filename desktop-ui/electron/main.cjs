const {app,BrowserWindow,ipcMain,dialog}=require("electron");
const path=require("node:path");
const fs=require("node:fs");
const {spawn}=require("node:child_process");
const {pathToFileURL}=require("node:url");
const {serializeBackendRequest,createBoundedLineReader}=require("./backend_protocol.cjs");

const dev=!app.isPackaged;
let backend=null;
let backendReady=null;
let nextId=1;
const pending=new Map();
let mainWindow=null;
const allowedMethods=new Set(["health","providers.list","providers.save","providers.remove","providers.test","projects.list","projects.create","projects.get","projects.update","projects.delete","projects.duplicate","memory.get","memory.save","master.plan","master.run","runs.list","runs.list_all","runs.get","workspace.inspect","workspace.read","proposals.apply","proposals.rollback","tests.run"]);

function rejectPending(message){
  for(const item of pending.values()){
    clearTimeout(item.timer);
    item.reject(new Error(message));
  }
  pending.clear();
}
function startBackend(){
  if(backend && backend.exitCode===null) return backendReady;
  const packaged=app.isPackaged;
  const script=path.join(__dirname,"backend_bridge.py");
  const packagedBackend=path.join(process.resourcesPath,"backend","DuoAIBackend.exe");
  if(packaged&&!fs.existsSync(packagedBackend))throw new Error("Packaged Python backend is missing: "+packagedBackend);
  const command=packaged?packagedBackend:(process.env.DUO_PYTHON||(process.platform==="win32"?"py":"python3"));
  const args=packaged?[]:(process.env.DUO_PYTHON?[script]:process.platform==="win32"?["-3","-u",script]:["-u",script]);
  const cwd=packaged?app.getPath("userData"):path.resolve(__dirname,"..","..");
  backend=spawn(command,args,{cwd,windowsHide:true,stdio:["pipe","pipe","pipe"]});
  const child=backend;
  backendReady=new Promise((resolve,reject)=>{
    let settled=false;
    const timer=setTimeout(()=>{
      if(!settled){
        settled=true;
        reject(new Error("Python backend did not start in time."));
        child.kill();
      }
    },10000);
    child.once("spawn",()=>{if(!settled){settled=true;clearTimeout(timer);resolve(true);}});
    child.once("error",error=>{
      if(!settled){settled=true;clearTimeout(timer);reject(new Error("Could not start Python backend: "+error.message));}
      if(backend===child){backend=null;backendReady=null;}
      rejectPending("Python backend process could not start.");
    });
  });
  const consumeResponseChunk=createBoundedLineReader(8_000_001,line=>{
    let message;
    try{message=JSON.parse(line);}catch{
      console.warn("[DuoAI] Python backend sent malformed protocol output.");
      rejectPending("Python backend sent a malformed response.");
      child.kill();
      return;
    }
    if(!message||typeof message!=="object"||Array.isArray(message)
      ||(!Object.prototype.hasOwnProperty.call(message,"id"))
      ||typeof message.ok!=="boolean"){
      console.warn("[DuoAI] Python backend sent an invalid response envelope.");
      rejectPending("Python backend sent an invalid response.");
      child.kill();
      return;
    }
    const item=pending.get(message.id);
    if(!item)return;
    pending.delete(message.id);
    clearTimeout(item.timer);
    if(message.ok)item.resolve(message.result);
    else item.reject(new Error(message.error||"Backend request failed."));
  },reason=>{
    const invalidEncoding=reason==="invalid-utf8";
    console.error(invalidEncoding
      ? "[DuoAI] Python backend sent invalid UTF-8 protocol output."
      : "[DuoAI] Python backend response exceeded the 8 MB protocol limit.");
    rejectPending(invalidEncoding
      ? "Python backend sent invalid UTF-8 output."
      : "Python backend sent an oversized response.");
    child.kill();
  });
  child.stdout.on("data",consumeResponseChunk);
  child.stdout.on("end",()=>consumeResponseChunk.finish());
  child.stderr.on("data",data=>console.warn("[DuoAI Python]",String(data).slice(0,2000)));
  child.stdin.on("error",error=>rejectPending("Python backend input stream failed: "+error.message));
  child.on("exit",(code,signal)=>{
    if(backend===child){backend=null;backendReady=null;}
    rejectPending("Python backend stopped ("+(code??signal??"unknown")+").");
  });
  return backendReady;
}
async function callBackend(method,args={}){
  if(typeof method!=="string"||!allowedMethods.has(method))throw new Error("Unsupported backend operation.");
  if(!args||typeof args!=="object"||Array.isArray(args))throw new Error("Backend arguments must be a plain object.");
  let serialized;
  try{serialized=JSON.stringify(args);}catch{throw new Error("Backend arguments must be JSON serializable.");}
  if(Buffer.byteLength(serialized,"utf8")>1_000_000)throw new Error("Backend arguments exceed the 1 MB limit.");
  await startBackend();
  if(!backend||backend.exitCode!==null)throw new Error("Python backend is not running.");
  if(pending.size>=128)throw new Error("DuoAI is handling too many backend requests. Wait for an operation to finish and try again.");
  if(nextId>=Number.MAX_SAFE_INTEGER)nextId=1;
  while(pending.has(nextId))nextId++;
  const id=nextId++;
  const requestLine=serializeBackendRequest(id,method,args);
  return new Promise((resolve,reject)=>{
    const timer=setTimeout(()=>{
      pending.delete(id);
      reject(new Error("Backend request timed out. The operation may still finish; check its run history before retrying."));
    },15*60*1000);
    pending.set(id,{resolve,reject,timer});
    backend.stdin.write(requestLine+"\n",error=>{
      if(error){
        const item=pending.get(id);
        if(item){clearTimeout(item.timer);pending.delete(id);reject(error);}
      }
    });
  });
}

function createWindow(){
  const win=new BrowserWindow({width:1480,height:940,minWidth:1120,minHeight:720,backgroundColor:"#F4F5F7",title:"DuoAI Studio",show:false,webPreferences:{preload:path.join(__dirname,"preload.cjs"),contextIsolation:true,nodeIntegration:false,sandbox:true,webSecurity:true,webviewTag:false}});
  mainWindow=win;
  win.once("ready-to-show",()=>win.show());
  win.on("closed",()=>{if(mainWindow===win)mainWindow=null;});
  win.webContents.setWindowOpenHandler(()=>({action:"deny"}));
  win.webContents.on("render-process-gone",(_event,details)=>{
    console.error("[DuoAI] Renderer process exited:",details.reason||"unknown");
  });
  const localRendererUrl=pathToFileURL(path.join(__dirname,"..","dist","index.html")).href;
  win.webContents.on("will-navigate",(event,url)=>{
    const allowed=dev?url.startsWith("http://127.0.0.1:5173/"):url===localRendererUrl;
    if(!allowed)event.preventDefault();
  });
  const loading=dev?win.loadURL("http://127.0.0.1:5173"):win.loadFile(path.join(__dirname,"..","dist","index.html"));
  loading.catch(error=>{
    console.error("[DuoAI] Renderer failed to load:",error);
    if(!win.isDestroyed())dialog.showErrorBox("DuoAI Studio could not start","The desktop interface could not be loaded. Check the installation and application logs.\\n\\n"+error.message);
  });
}
ipcMain.handle("duo:backend",(event,method,args)=>{
  if(event.sender!==mainWindow?.webContents||event.senderFrame!==event.sender.mainFrame)throw new Error("Untrusted renderer is not allowed to access the backend.");
  return callBackend(method,args);
});
ipcMain.handle("duo:choose-project-folder",async(event)=>{
  if(event.sender!==mainWindow?.webContents||event.senderFrame!==event.sender.mainFrame)throw new Error("Untrusted renderer is not allowed to open the project folder picker.");
  const win=BrowserWindow.fromWebContents(event.sender);
  const result=await dialog.showOpenDialog(win,{title:"Choose a project folder",properties:["openDirectory","createDirectory"]});
  if(result.canceled||!result.filePaths.length)return null;
  return result.filePaths[0];
});
const hasSingleInstanceLock=app.requestSingleInstanceLock();
if(!hasSingleInstanceLock){app.quit();}
else{
  app.on("second-instance",()=>{
    if(!mainWindow){createWindow();return;}
    if(mainWindow.isMinimized())mainWindow.restore();
    mainWindow.show();
    mainWindow.focus();
  });
  app.whenReady().then(()=>{startBackend().catch(error=>console.warn("[DuoAI] "+error.message));createWindow();});
}
app.on("before-quit",()=>{
  rejectPending("DuoAI Studio is closing.");
  if(backend){backend.stdin.end();backend.kill();backend=null;}
  backendReady=null;
});
app.on("activate",()=>{if(BrowserWindow.getAllWindows().length===0)createWindow();});
app.on("window-all-closed",()=>{if(process.platform!=="darwin")app.quit();});
