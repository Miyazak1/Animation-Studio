using System.Linq;
using System;
using System.Drawing;
using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;
using System.Windows.Forms;
using System.Collections.Generic;
partial class Studio {
 [StructLayout(LayoutKind.Sequential)] struct Rect32 {public int L,T,R,B;}
 [StructLayout(LayoutKind.Sequential)] struct Place {
 public int length,flags,show; public Point min,max; public Rect32 normal;
 }
 [DllImport("user32.dll")] static extern bool GetWindowPlacement(IntPtr w,ref Place p);
 [DllImport("user32.dll")] static extern bool SetWindowPlacement(IntPtr w,ref Place p);
 [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr w,out Rect32 r);
 [DllImport("user32.dll")] static extern bool SetWindowPos(IntPtr w,IntPtr after,int x,int y,int cx,int cy,uint flags);
 [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr w);
 [DllImport("user32.dll")] static extern bool IsIconic(IntPtr w);
 [DllImport("user32.dll")] static extern bool IsZoomed(IntPtr w);
 [DllImport("user32.dll")] static extern IntPtr GetWindow(IntPtr w,uint cmd);
 [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr w,out int pid);
 [DllImport("dwmapi.dll")] static extern int DwmGetWindowAttribute(IntPtr w,int attr,out Rect32 r,int size);
 delegate bool Walker(IntPtr h,IntPtr ctx);
 [DllImport("user32.dll")] static extern bool EnumWindows(Walker f,IntPtr ctx);
 IntPtr partner=IntPtr.Zero; int partnerPid;
 Place initialPartner,initialStudio,beforeFull;
 bool immersive,paired,changing;
 int ratio=33;
 string PrefFile {get{return Path.Combine(profile,"layout34.txt");}}
 void ReadLayout(){
 if(test)return;
 try{
 var a=Array.ConvertAll(File.ReadAllText(PrefFile).Split(','),int.Parse);
 Rectangle r=new Rectangle(a[0],a[1],a[2],a[3]);
 var area=Screen.FromRectangle(r).WorkingArea;
 if(r.Width>=510&&r.Height>=430&&area.Contains(r)){StartPosition=FormStartPosition.Manual;Bounds=r;}
 ratio=Math.Max(25,Math.Min(55,a[4]));
 if(a[5]==1)WindowState=FormWindowState.Maximized;
 }catch{}
 }
 void SaveLayout(){
 if(test||paired||immersive)return;
 try{var r=WindowState==FormWindowState.Normal?Bounds:RestoreBounds;
 Directory.CreateDirectory(profile);File.WriteAllText(PrefFile,String.Join(",",new int[]{r.X,r.Y,r.Width,r.Height,ratio,WindowState==FormWindowState.Maximized?1:0}));}catch{}
 }
 static Place CapturePlace(IntPtr w){
 var p=new Place();p.length=Marshal.SizeOf(p);
 if(!GetWindowPlacement(w,ref p))throw new Exception("窗口不可用");return p;
 }
 static bool IsCodex(int pid){
 try{using(var p=Process.GetProcessById(pid)){
 if(p.SessionId!=Process.GetCurrentProcess().SessionId)return false;
 string n=p.ProcessName.ToLowerInvariant();
 if(n!="codex"&&n!="chatgpt")return false;
 string path=p.MainModule.FileName.ToLowerInvariant();
 return path.Contains(@"\openai.codex_") || (n=="codex"&&path.Contains(@"\codex\")&&!path.Contains(@"\bin\"));
 }}catch{return false;}
 }
 static readonly Dictionary<string,string> clients=new Dictionary<string,string>(StringComparer.OrdinalIgnoreCase){
 {"WorkBuddy","workbuddy"},{"Claude","claude"},{"Claude Code","claude"},{"Cursor","cursor"},{"TRAE","trae"},{"Trae CN","trae"},{"TRAE-CN","trae"},{"Windsurf","windsurf"},{"Code","vscode"},{"Code - Insiders","vscode"},{"Antigravity","antigravity"},{"Qoder","qoder"},{"Kiro","kiro"},{"OpenCode","opencode"},{"ChatGPT","chatgpt"},{"ChatGPTDesktop","chatgpt"},{"Copilot","copilot"}
 };
 string partnerKind="codex";
 Dictionary<string,Tuple<IntPtr,int>> choices=new Dictionary<string,Tuple<IntPtr,int>>();
 [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern int GetWindowText(IntPtr h,System.Text.StringBuilder s,int size);
 static string Kind(int pid,out string name){
 name="";
 if(IsCodex(pid))return "codex";
 try{using(var p=Process.GetProcessById(pid)){
 name=p.ProcessName;
 string kind;
 if(clients.TryGetValue(name,out kind))return kind;
 if(new[]{"chrome","msedge","firefox","brave","vivaldi","opera","arc","zen","windowsTerminal","conhost","wezterm-gui","alacritty","powershell","pwsh","cmd","warp","mintty","tabby","wt"}.Any(x=>x.Equals(p.ProcessName,StringComparison.OrdinalIgnoreCase)))return "manual";
 }}catch{}
 return "";
 }
 static void EachPartner(Action<IntPtr,int,string,string> add){
 int self=Process.GetCurrentProcess().Id;
 EnumWindows(delegate(IntPtr h,IntPtr ctx){
 if(!IsWindowVisible(h)||GetWindow(h,4)!=IntPtr.Zero)return true;
 int id;GetWindowThreadProcessId(h,out id);if(id==self)return true;
 Rect32 b;GetWindowRect(h,out b);
 if(!IsIconic(h)&&(b.R-b.L<350||b.B-b.T<250))return true;
 string name;var kind=Kind(id,out name);
 if(kind!="")add(h,id,kind,name);
 return true;
 },IntPtr.Zero);
 }
 object WindowChoices(){
 choices.Clear();var result=new List<object>();
 EachPartner(delegate(IntPtr h,int pid,string kind,string process){
 var title=new System.Text.StringBuilder(140);GetWindowText(h,title,title.Capacity);
 var key=Guid.NewGuid().ToString("N");choices[key]=Tuple.Create(h,pid);
 result.Add(new{key=key,kind=kind,process=process,title=title.ToString()});
 });
 return result;
 }
 static IntPtr FindPartner(string kind="codex"){
 IntPtr chosen=IntPtr.Zero;int matches=0;
 if(kind=="manual")return chosen;
 EachPartner(delegate(IntPtr h,int pid,string k,string name){
 if(k!=kind)return;
 matches++;if(chosen==IntPtr.Zero||IsIconic(chosen))chosen=h;
 });
 if(matches>1&&kind!="codex")throw new Exception("存在多个同类窗口，请在窗口模式中选择具体窗口");
 return chosen;
 }
 IntPtr Target(string kind,string key){
 if(String.IsNullOrEmpty(key))return FindPartner(kind);
 Tuple<IntPtr,int> found;int pid;
 if(!choices.TryGetValue(key,out found)||GetWindowThreadProcessId(found.Item1,out pid)==0||pid!=found.Item2||!IsWindowVisible(found.Item1))return IntPtr.Zero;
 string n;return Kind(pid,out n)==kind?found.Item1:IntPtr.Zero;
 }
 bool PartnerAlive(){
 int pid;return partner!=IntPtr.Zero && GetWindowThreadProcessId(partner,out pid)!=0 && pid==partnerPid;
 }
 static Rect32 VisibleRect(IntPtr w){
 Rect32 r;if(DwmGetWindowAttribute(w,9,out r,16)!=0||r.R<=r.L)GetWindowRect(w,out r);return r;
 }
 void Tile(int requested){
 var a=Screen.FromHandle(partner).WorkingArea;
 if(a.Width<960||a.Height<430)throw new Exception("屏幕空间不足，无法并排");
 if(IsIconic(partner)||IsZoomed(partner))ShowWindow(partner,9);
 if(IsIconic(partner)||IsZoomed(partner))ShowWindow(partner,9);
 WindowState=FormWindowState.Normal;
 int split=Math.Min(a.Width-510,Math.Max(400,(int)Math.Round(a.Width*requested/100.0)));
 Rect32 raw;GetWindowRect(partner,out raw);var b=VisibleRect(partner);
 int l=Math.Max(0,Math.Min(25,b.L-raw.L)),r=Math.Max(0,Math.Min(25,raw.R-b.R)),bottom=Math.Max(0,Math.Min(25,raw.B-b.B));
 if(!SetWindowPos(partner,IntPtr.Zero,a.Left-l,a.Top,split+l+r,a.Height+bottom,0x14))throw new Exception("无法调整 协作窗口，请检查两个应用的权限");
 GetWindowRect(partner,out raw);
 int edge=raw.R-r;
 if(edge<a.Left+380||edge>a.Right-510)throw new Exception("协作应用最小宽度过大，请换用更宽的显示器");
 Bounds=Rectangle.FromLTRB(edge,a.Top,a.Right,a.Bottom);
 ratio=requested;
 if(Opacity>0){ShowWindow(partner,5);SetForegroundWindow(Handle);}
 }
 void EndFull(){
 if(!immersive)return;
 immersive=false;WindowState=FormWindowState.Normal;
 SetWindowPlacement(Handle,ref beforeFull);
 }
 void EndPair(){
 if(!paired)return;
 paired=false;
 bool ok=!PartnerAlive()||SetWindowPlacement(partner,ref initialPartner);
 partner=IntPtr.Zero;
 WindowState=FormWindowState.Normal;
 SetWindowPlacement(Handle,ref initialStudio);
 if(!ok)throw new Exception("协作窗口原位置恢复失败，请检查窗口权限");
 }
 void LayoutNotice(string note){
 if(view==null||IsDisposed)return;
 view.PostWebMessageAsJson(json.Serialize(new {type="layout",paired=paired,full=immersive,ratio=ratio,agent=partnerKind,message=note}));
 }
 void ChangeLayout(string cmd,int split,string agent="",string key=""){
 if(changing)return;changing=true;string note="";
 try{
 if(cmd=="full"){
 if(immersive)EndFull();
 else{
 beforeFull=CapturePlace(Handle);
 var bounds=Screen.FromHandle(Handle).Bounds;
 WindowState=FormWindowState.Normal;Bounds=bounds;immersive=true;if(Opacity>0)SetForegroundWindow(Handle);
 }
 }else if(cmd=="solo"){EndFull();EndPair();}
 else if(cmd=="pair"){
 EndFull();
 if(test)throw new Exception("只读检查不移动其他窗口");
 if(String.IsNullOrEmpty(agent))agent=paired?partnerKind:"codex";
 if(!paired||agent!=partnerKind||key!=""){
 IntPtr target;
 try{target=Target(agent,key);}catch(Exception e){note=e.Message;return;}
 if(target==IntPtr.Zero){note="未找到对应客户端，请打开它并选择具体窗口";return;}
 if(paired&&target!=partner)EndPair();
 if(!paired){
 partner=target;partnerKind=agent;
 GetWindowThreadProcessId(partner,out partnerPid);
 initialPartner=CapturePlace(partner);initialStudio=CapturePlace(Handle);
 SaveLayout();paired=true;
 }
 }
 if(!PartnerAlive())throw new Exception("协作窗口已关闭");
 Tile(split>=25&&split<=55?split:ratio);
 }
 }catch(Exception e){note=e.Message;try{EndFull();EndPair();}catch{}}
 finally{changing=false;LayoutNotice(note);}
 }
 void CheckPartner(){
 if(paired&&!changing&&!PartnerAlive()){EndFull();EndPair();LayoutNotice("协作窗口已关闭，已恢复独立窗口");}
 }
 void FinishLayout(){
 try{EndFull();EndPair();SaveLayout();}catch{}
 }
}
