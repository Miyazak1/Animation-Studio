using System;
using System.IO;
using System.Text;
using System.Linq;
using System.Drawing;
using System.Diagnostics;
using System.Threading;
using System.Threading.Tasks;
using System.Runtime.InteropServices;
using System.Windows.Forms;
using System.Web.Script.Serialization;
using System.Collections.Generic;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;
using Obj=System.Collections.Generic.Dictionary<string,object>;
[assembly:System.Reflection.AssemblyFileVersion("4.1.0.0")]
[assembly:System.Reflection.AssemblyProduct("Animation Studio")]
partial class Studio : Form {
 [DllImport("user32.dll")]static extern bool ReleaseCapture();
 [DllImport("user32.dll")]static extern IntPtr SendMessage(IntPtr w,int msg,IntPtr p,IntPtr q);
 [DllImport("user32.dll")]static extern bool SetForegroundWindow(IntPtr w);
 [DllImport("user32.dll")]static extern bool ShowWindow(IntPtr w,int mode);
 [DllImport("user32.dll")]static extern bool SetProcessDpiAwarenessContext(IntPtr v);
 [DllImport("kernel32.dll",CharSet=CharSet.Unicode)]static extern bool SetDllDirectory(string dir);
 static string home=AppDomain.CurrentDomain.BaseDirectory;
 static bool test;
 static string profile=Path.Combine(Environment.GetEnvironmentVariable("LOCALAPPDATA"),"AnimationStudio","V3");
 static string control="制作总控",url="https://studio.local/index.html";
 static string check=Path.Combine(control,"V41检查.txt");
 static string stamp(string name){return File.GetLastWriteTimeUtc(Path.Combine(control,name)).Ticks.ToString();}
 string last="",focus="",token=Guid.NewGuid().ToString("N");
 WebView2 web=new WebView2();
 CoreWebView2 view;
 JavaScriptSerializer json=new JavaScriptSerializer{MaxJsonLength=64000000};
 System.Windows.Forms.Timer timer=new System.Windows.Forms.Timer{Interval=850};
 static void Fail(Exception e){
 if(test){File.WriteAllText(check,e.ToString());Environment.Exit(1);}
 else MessageBox.Show(e.Message,"Animation Studio 4.1");}
 [STAThread] static void Main(string[] args){
 Directory.SetCurrentDirectory(home);
 test=args.Contains("--check");
 SetDllDirectory(Path.Combine(home,"studio-host","bin"));
 try{SetProcessDpiAwarenessContext(new IntPtr(-4));}catch{}
 using(var mutex=new Mutex(false,"Local\\AnimationStudio-"+(test?"Test":"V3"))){
 if(!mutex.WaitOne(0)){
 foreach(var p in Process.GetProcessesByName(Process.GetCurrentProcess().ProcessName))if(p.MainWindowHandle!=IntPtr.Zero){ShowWindow(p.MainWindowHandle,9);SetForegroundWindow(p.MainWindowHandle);break;}
 return;}
 try{Application.EnableVisualStyles();Application.Run(new Studio());}catch(Exception e){Fail(e);}
 }}
 public Studio(){
 Text="Animation Studio 4.1";Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath);
 FormBorderStyle=FormBorderStyle.None; BackColor=Color.FromArgb(16,16,16);
 StartPosition=FormStartPosition.CenterScreen;MinimumSize=new Size(510,430);
 var area=Screen.PrimaryScreen.WorkingArea;
 Size=new Size(Math.Min(1570,area.Width-36),Math.Min(910,area.Height-32));
 if(test){ShowInTaskbar=false;Opacity=0;Size=new Size(1520,895);}
 ReadLayout();FormClosing+=(o,e)=>FinishLayout();
 web.Dock=DockStyle.Fill;web.DefaultBackgroundColor=BackColor;Controls.Add(web);
 Shown+=async(o,e)=>{try{await Start();}catch(Exception x){Fail(x);Close();}};
 FormClosed+=(o,e)=>timer.Stop();
 }
 protected override CreateParams CreateParams{get{var p=base.CreateParams;p.Style|=0x20000|0x10000;return p;}}
 void Maximize(){MaximizedBounds=Screen.FromControl(this).WorkingArea;WindowState=WindowState==FormWindowState.Maximized?FormWindowState.Normal:FormWindowState.Maximized;}
 async Task Start(){
 var dataDir=test?Path.Combine(Environment.GetEnvironmentVariable("TEMP"),"AnimationStudioV3-check-"+Guid.NewGuid().ToString("N")):profile;
 Directory.CreateDirectory(dataDir);
 var env=await CoreWebView2Environment.CreateAsync(null,dataDir);
 await web.EnsureCoreWebView2Async(env);view=web.CoreWebView2;
 view.Settings.IsPasswordAutosaveEnabled=false;view.Settings.IsGeneralAutofillEnabled=false;view.Settings.AreDevToolsEnabled=false;view.Settings.IsStatusBarEnabled=false;view.Settings.IsZoomControlEnabled=false;view.Settings.AreDefaultContextMenusEnabled=false;
 view.SetVirtualHostNameToFolderMapping("studio.local",Path.Combine(home,"studio-ui"),CoreWebView2HostResourceAccessKind.Deny);
 view.SetVirtualHostNameToFolderMapping("media.local",Path.Combine(home,control,"原件"),CoreWebView2HostResourceAccessKind.Allow);
 view.NavigationStarting+=(o,e)=>{if(e.Uri!=url)e.Cancel=true;};
 view.NewWindowRequested+=(o,e)=>e.Handled=true;
 view.PermissionRequested+=(o,e)=>e.State=CoreWebView2PermissionState.Deny;
 view.WebMessageReceived+=Message;
 view.NavigationCompleted+=async(o,e)=>{if(test)try{await Smoke();}catch(Exception ex){Fail(ex);}};
 view.Navigate(url);last=stamp("studio.sqlite3");
 timer.Tick+=(o,e)=>{
 if(test||view.Source!=url)return;CheckPartner();
 if(last!=stamp("studio.sqlite3")){last=stamp("studio.sqlite3");view.PostWebMessageAsJson("{\"type\":\"refresh\"}");}
 var f=Path.Combine(control,"focus.json");
 if(File.Exists(f)&&focus!=stamp("focus.json")&&DateTime.UtcNow.Subtract(File.GetLastWriteTimeUtc(f)).TotalMinutes<2){
 try{var msg=json.Deserialize<Obj>(File.ReadAllText(f));var ack=Path.Combine(control,"focus-ack.json");if(!File.Exists(ack)||!File.ReadAllText(ack).Contains((string)msg["token"])){
 msg["type"]="focus";view.PostWebMessageAsJson(json.Serialize(msg));}focus=stamp("focus.json");}catch(IOException){}}
 };timer.Start();
 }
 static string PythonPath(){
 var venv=Path.Combine(home,@".venv\Scripts\python.exe");
 if(File.Exists(venv))return venv;
 return Environment.GetEnvironmentVariable("ANIMATION_PYTHON")??"python.exe";
 }
 static string Call(string request){
 var py=PythonPath();
 var start=new ProcessStartInfo(py,"-E -s -B local-tools/studio.py"){UseShellExecute=false,CreateNoWindow=true,RedirectStandardInput=true,RedirectStandardOutput=true,StandardOutputEncoding=Encoding.UTF8,WorkingDirectory=home};
 using(var p=Process.Start(start)){var b=Encoding.UTF8.GetBytes(request);p.StandardInput.BaseStream.Write(b,0,b.Length);p.StandardInput.Close();var raw=p.StandardOutput.ReadToEnd();p.WaitForExit();
 if(raw.Length==0)throw new Exception("本地工具没有应答");return raw;}}
 void Save(Obj a){
 a["window"]=token;a["pid"]=Process.GetCurrentProcess().Id;a["at"]=DateTimeOffset.Now.ToString("o");
 var path=Path.Combine(control,"selection.json");var tmp=path+"."+token+".tmp";
 File.WriteAllText(tmp,json.Serialize(a),new UTF8Encoding(false));if(File.Exists(path))File.Replace(tmp,path,null);else File.Move(tmp,path);}
 async void Message(object sender,CoreWebView2WebMessageReceivedEventArgs e){
 if(e.Source!=url)return;
 int q=0;
 try{
 var a=json.Deserialize<Obj>(e.WebMessageAsJson);var op=(string)a["op"];
 if(op=="window"){var cmd=(string)a["cmd"];
 if(cmd=="min")WindowState=FormWindowState.Minimized;
 if(cmd=="max"){if(paired||immersive)ChangeLayout("solo",0);else Maximize();}if(cmd=="exit")Close();
 if(cmd=="full"||cmd=="pair"||cmd=="solo"){ChangeLayout(cmd,a.ContainsKey("ratio")?Convert.ToInt32(a["ratio"]):0,a.ContainsKey("agent")?(string)a["agent"]:"",a.ContainsKey("windowKey")?(string)a["windowKey"]:"");return;}
 if(cmd=="drag"||cmd.StartsWith("edge")){
 if(paired||immersive)return;int code=cmd=="drag"?2:int.Parse(cmd.Substring(4));if(code==2||code>=10&&code<=17){ReleaseCapture();SendMessage(Handle,0xA1,new IntPtr(code),IntPtr.Zero);}}
 return;}
 if(op=="selection"){
 if(test)return;
 object requestId;
 a.TryGetValue("requestId",out requestId);
 string error="";
 try{Save(a);}
 catch(IOException){error="选择记录写入失败，请重试";}
 catch(UnauthorizedAccessException){error="无法写入项目的选择记录，请检查权限";}
 catch(Exception){error="未能保存选择，请刷新后重试";}
 view.PostWebMessageAsJson(json.Serialize(new{type="synced",requestId=requestId,ok=error.Length==0,error=error}));
 return;}
 if(op=="ack"){
 if(!test)File.WriteAllText(Path.Combine(control,"focus-ack.json"),json.Serialize(a));return;}
 q=Convert.ToInt32(a["q"]);
 if(op=="partners"||op=="clipboard"||op=="copyMcp"){
 object data=null;
 if(!test){
 if(op=="partners")data=WindowChoices();
 else if(op=="copyMcp"){
 var exe=PythonPath();
 Clipboard.SetText(json.Serialize(new{mcpServers=new{animation_studio=new{command=exe,args=new[]{"-E","-s","-B",Path.Combine(home,"local-tools","agent_mcp.py")}}}}));
 }else Clipboard.SetText((string)a["text"]);
 }
 view.PostWebMessageAsJson(json.Serialize(new{q=q,result=new{ok=true,data=data}}));return;
 }
 if(!new[]{"provider","saveprovider","forgetprovider","testprovider","quote","generate","pollvideo","cancelvideo","reconcile","cloudjobs","packet","handoff","desktop","review","pin","annotation","document","cut","newfiles","scanadd","openblend","editlock","editunlock","editack"}.Contains(op))throw new Exception("操作不可用");
 if(op=="review")a["source"]="导演·桌面";
 if(test&&op!="provider"&&op!="desktop"&&op!="document"&&op!="newfiles")throw new Exception("只读检查");
 var req=json.Serialize(a);var result=await Task.Run(()=>Call(req));
 if(!IsDisposed)view.PostWebMessageAsJson("{\"q\":"+q+",\"result\":"+result+"}");
 }catch(Exception ex){if(test){Fail(ex);return;}if(q!=0)view.PostWebMessageAsJson(json.Serialize(new{q=q,result=new{ok=false,error=ex.Message}}));}}

 async Task Smoke(){
 for(int i=0;i<80;i++){if(await view.ExecuteScriptAsync("!!window.ready")=="true")break;await Task.Delay(150);}
 if(await view.ExecuteScriptAsync("!!window.ready")!="true")throw new Exception(await view.ExecuteScriptAsync("document.body.innerText.slice(0,500)"));
 var log=new List<string>();
 foreach(string name in new[]{"partners","collab","settings","generate","workspace","modeling","routes","board","worlds","design","space","keyframes","animatic","acting","prompts","sequence","rework","finishing","sound","delivery","writing","library","viewer","compare","review","shots","production","overview","samples","wall","cuts","docs","dialog"}){
 Size=name=="collab"?new Size(1110,940):name=="viewer"?new Size(850,785):new Size(1520,895);
 await view.ExecuteScriptAsync("window.preview('"+name+"')");await Task.Delay(460);
 var msg=await view.ExecuteScriptAsync("window.testInfo()");
 log.Add(name+" "+msg);
 if(name=="modeling"||name=="routes"||name=="partners"||name=="collab"||name=="settings"||name=="generate"||name=="board"||name=="workspace"||name=="writing"||name=="overview"||name=="library"||name=="viewer"||name=="compare"||name=="production"||name=="dialog"){
 using(var stream=File.Create(Path.Combine(control,"V41-"+name+".png")))await view.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Png,stream);}
 }
 Size=new Size(530,660);
 await view.ExecuteScriptAsync("window.preview('viewer')");await Task.Delay(520);
 log.Add("narrow "+await view.ExecuteScriptAsync("window.testInfo()"));
 await view.ExecuteScriptAsync("window.transportTest()");await Task.Delay(1500);
 log.Add("transport "+await view.ExecuteScriptAsync("window.testInfo()"));
 File.WriteAllLines(check,log);Close();}
}
