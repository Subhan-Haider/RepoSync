using System;
using System.Windows.Forms;
using System.IO;
using System.Diagnostics;
using System.Threading;
using Microsoft.Win32;

partial class Setup {
 static void Upgrade(string[] args) {
   string root=Path.GetFullPath(args[2]);
   bool portable=args[3]=="portable";
   if(!portable && !root.Equals(Registered(false)??home,StringComparison.OrdinalIgnoreCase)) throw new Exception("Unknown installation");
   string self=args[5];
   string id=Guid.NewGuid().ToString("N");
   string stage=Path.Combine(root,".update-"+id), old=Path.Combine(root,".previous-"+id);
   string target=Path.Combine(root,"Branchport.exe");
   string flags=(portable?" --portable":"")+(args[4]=="tray"?" --tray":"");
   string log=Path.Combine(Path.GetDirectoryName(self),"install.log");
   string ready=Path.Combine(stage,"started");
   try {
     var parent=Process.GetProcessById(int.Parse(args[1]));
     if(!parent.MainModule.FileName.Equals(target,StringComparison.OrdinalIgnoreCase)) throw new Exception("Unexpected parent");
     File.WriteAllText(Path.Combine(Path.GetDirectoryName(self),"handoff-"+args[1]),id);
     if(!parent.WaitForExit(180000)) throw new Exception("Application still active");
   } catch(Exception e) { File.WriteAllText(log,e.Message);return; }
   string[] names=portable?new[]{"_internal","Branchport.exe"}:new[]{"_internal","Branchport.exe","installed.files","Setup.exe"};
   int saved=0,placed=0;
   try {
     var extract=Process.Start(self,"/S /extract /D="+stage);
     extract.WaitForExit();
     if(extract.ExitCode!=0)throw new Exception("Extraction failed");

     var info=new ProcessStartInfo(Path.Combine(stage,"Branchport.exe"),"--smoke");
     info.WorkingDirectory=stage;
     var smoke=Process.Start(info);
     if(!smoke.WaitForExit(90000)||smoke.ExitCode!=0)throw new Exception("Staging check failed");
     Directory.CreateDirectory(old);
     foreach(string name in names) {
       MovePart(root,old,name);saved++;
     }
     foreach(string name in names) {
       MovePart(stage,root,name);placed++;
     }
     var child=Process.Start(target,flags+" --updated "+id);
     for(int n=0;n<600 && !File.Exists(ready);n++) {
       if(child.WaitForExit(200))throw new Exception("New version exited during startup");
     }
     if(!File.Exists(ready)) {
       File.WriteAllText(log,"Startup unconfirmed. Previous binaries retained at "+old);
       return;
     }
     File.WriteAllText(log,"Installed "+Application.ProductVersion);
     if(!portable)using(var reg=Registry.CurrentUser.OpenSubKey(key,true)){
       if(reg!=null){
         reg.SetValue("DisplayVersion",Application.ProductVersion);
         reg.SetValue("InstallLocation",root);
         reg.SetValue("UninstallString","\""+Path.Combine(root,"Setup.exe")+"\"");
       }
     }
   }catch(Exception e){
     File.WriteAllText(log,e.Message+" Previous files: "+old);
     if(File.Exists(ready))return;
     for(int n=placed-1;n>=0;n--)MovePart(root,stage,names[n]);
     for(int n=saved-1;n>=0;n--)MovePart(old,root,names[n]);
     Process.Start(target,flags+" --rollback");
   }
 }
 static void MovePart(string from,string to,string name){
   string a=Path.Combine(from,name),b=Path.Combine(to,name);
   if(Directory.Exists(a))Directory.Move(a,b);else File.Move(a,b);
 }
}
