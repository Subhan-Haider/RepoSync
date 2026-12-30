using System;
using System.Windows.Forms;
using System.IO;
using System.Diagnostics;
using Microsoft.Win32;

partial class Setup {
 static void Upgrade(string[] args) {
   string root=Path.GetFullPath(args[2]);
   bool portable=args[3]=="portable";
   if(!portable && !root.Equals(Registered(false)??home,StringComparison.OrdinalIgnoreCase)) throw new Exception("Unknown installation");
   string self=args[5];
   string id=Guid.NewGuid().ToString("N");
   string stage=Path.Combine(root,".update-"+id), old=Path.Combine(root,".previous-"+id);
   string target=Path.Combine(root,"RepoSync.exe");
   string flags=(portable?" --portable":"")+(args[4]=="tray"?" --tray":"");
   string log=Path.Combine(Path.GetDirectoryName(self),"install.log");
   string ready=Path.Combine(stage,"started");
   try {
     var parent=Process.GetProcessById(int.Parse(args[1]));
     if(!parent.MainModule.FileName.Equals(target,StringComparison.OrdinalIgnoreCase)) throw new Exception("Unexpected parent");
     File.WriteAllText(Path.Combine(Path.GetDirectoryName(self),"handoff-"+args[1]),id);
     if(!parent.WaitForExit(180000)) throw new Exception("Application still active");
   } catch(Exception e) { LogUpgrade(log,e.Message);return; }
   string[] names=portable?new[]{"_internal","RepoSync.exe"}:new[]{"_internal","RepoSync.exe","installed.files","Setup.exe"};
   int saved=0,placed=0;
   Process child=null;
   bool confirmed=false;
   try {
     var extract=Process.Start(self,"/S /extract /D="+stage);
     extract.WaitForExit();
     if(extract.ExitCode!=0)throw new Exception("Extraction failed");

     var info=new ProcessStartInfo(Path.Combine(stage,"RepoSync.exe"),"--smoke");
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
     child=Process.Start(target,flags+" --updated "+id);
     for(int n=0;n<600 && !File.Exists(ready);n++) {
       if(child.WaitForExit(200))throw new Exception("New version exited during startup");
     }
     if(!File.Exists(ready))throw new Exception("New version did not confirm startup");
     confirmed=true;
     if(!portable)using(var reg=Registry.CurrentUser.OpenSubKey(key,true)){
       if(reg!=null){
         reg.SetValue("DisplayVersion",Application.ProductVersion);
         reg.SetValue("InstallLocation",root);
         reg.SetValue("UninstallString","\""+Path.Combine(root,"Setup.exe")+"\"");
       }
     }
     LogUpgrade(log,"Installed "+Application.ProductVersion);
   }catch(Exception e){
     if(confirmed){LogUpgrade(log,e.Message+" Previous files: "+old);return;}
     try {
       if(child!=null && !child.HasExited){
         try {child.Kill();} catch(InvalidOperationException){if(!child.HasExited)throw;}
         if(!child.WaitForExit(10000))throw new Exception("New version did not stop");
       }
       for(int n=placed-1;n>=0;n--)MovePart(root,stage,names[n]);
       for(int n=saved-1;n>=0;n--)MovePart(old,root,names[n]);
       LogUpgrade(log,e.Message+" Previous version restored.");
       Process.Start(target,flags+" --rollback");
     }catch(Exception rollback){
       LogUpgrade(log,e.Message+" Recovery could not finish: "+rollback.Message+" Previous files: "+old);
       throw;
     }
   }finally{
     if(child!=null)child.Dispose();
   }
 }
 static void LogUpgrade(string path,string message){
   try {File.WriteAllText(path,message);}
   catch(IOException){Console.WriteLine(message);}
   catch(UnauthorizedAccessException){Console.WriteLine(message);}
 }
 static void MovePart(string from,string to,string name){
   string a=Path.Combine(from,name),b=Path.Combine(to,name);
   if(Directory.Exists(a))Directory.Move(a,b);else File.Move(a,b);
 }
}
