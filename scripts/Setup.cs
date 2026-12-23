using System;
using System.IO;
using System.Linq;
using System.Windows.Forms;
using System.Diagnostics;
using Microsoft.Win32;
using System.Security.Principal;
using System.Reflection;
[assembly: AssemblyVersion("BUILD_NUMBER.0")]
[assembly: AssemblyInformationalVersion("VERSION_TEXT")]
partial class Setup {
 static string key=@"Software\Microsoft\Windows\CurrentVersion\Uninstall\Branchport";
 static string local=Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
 static string home=Path.Combine(local,"Programs","Branchport");
 static string programs=Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles);
 static bool Same(string a,string b){return String.Equals(a,b,StringComparison.OrdinalIgnoreCase);}
 static string Registered(bool machine){
   using(var reg=(machine?Registry.LocalMachine:Registry.CurrentUser).OpenSubKey(key)){
     if(reg==null)return null;
     return reg.GetValue("InstallLocation") as string??(machine?null:home);
   }
 }
 static void Check(string path,bool machine,long bytes){
   if(!System.Text.RegularExpressions.Regex.IsMatch(path,@"^[a-zA-Z]:\\")||path.Length>120||path.Length<5||
      path.Substring(2).Contains(":")||path.Split('\\').Any(x=>x.EndsWith(".")||x.EndsWith(" ")))throw new Exception("Choose a shorter absolute path on a fixed local drive.");
   string dir=Path.GetFullPath(path);
   if(machine&&!Same(dir,Path.Combine(programs,"Branchport")))throw new Exception("Shared installations must use Program Files.");
   for(var p=new DirectoryInfo(dir);p!=null;p=p.Parent)
     if(p.Exists&&(p.Attributes&FileAttributes.ReparsePoint)!=0)throw new Exception("Choose a location without junctions or symbolic links.");
   string prior=Registered(machine);
   if(prior!=null&&!Same(prior,dir))throw new Exception("Upgrade in the original folder or uninstall first.\n"+prior);
   if(File.Exists(dir)||Directory.Exists(dir)&&Directory.EnumerateFileSystemEntries(dir).Any()&&
      (!Same(prior,dir)||!File.Exists(Path.Combine(dir,"installed.files"))))throw new Exception("Choose an empty folder. Existing project files are protected.");
   var drive=new DriveInfo(Path.GetPathRoot(dir));
   if(drive.DriveType!=DriveType.Fixed||drive.AvailableFreeSpace<bytes)throw new Exception("Choose a fixed drive with enough free space.");
   foreach(string name in new[]{"Branchport.exe","Setup.exe","installed.files","_internal"}){
     var f=Path.Combine(dir,name);
     if((File.Exists(f)||Directory.Exists(f))&&(File.GetAttributes(f)&FileAttributes.ReparsePoint)!=0)throw new Exception("Linked application files are not supported.");
     if(File.Exists(f)){
       if(machine && !new WindowsPrincipal(WindowsIdentity.GetCurrent()).IsInRole(WindowsBuiltInRole.Administrator))continue;
       using(File.Open(f,FileMode.Open,FileAccess.ReadWrite,FileShare.None)){}
     }
   }
 }
 static int Git(){
   foreach(var prefix in new[]{programs,Path.Combine(local,"Programs")}){
     string git=Path.Combine(prefix,"Git","cmd","git.exe");
     if(!File.Exists(git)||!File.Exists(Path.Combine(prefix,"Git","mingw64","bin","git-credential-manager.exe")))continue;
     using(var p=Process.Start(new ProcessStartInfo(git,"--version"){UseShellExecute=false,CreateNoWindow=true,RedirectStandardOutput=true})){
       if(p.WaitForExit(8000)&&p.ExitCode==0){
         var version=p.StandardOutput.ReadToEnd().Trim();
         if(version.StartsWith("git version ")){Console.WriteLine(version);return 0;}
       }
     }
   }
   return 1;
 }
 static void Commit(string root,string stage){
   string old=Path.Combine(root,".previous-"+Guid.NewGuid().ToString("N"));
   var saved=new System.Collections.Generic.Stack<string>();
   var placed=new System.Collections.Generic.Stack<string>();
   Directory.CreateDirectory(old);
   try{
     foreach(var name in new[]{"_internal","Branchport.exe","installed.files","Setup.exe"}){
       string f=Path.Combine(root,name);
       if(File.Exists(f)||Directory.Exists(f)){MovePart(root,old,name);saved.Push(name);}
       MovePart(stage,root,name);placed.Push(name);
     }
   }catch{
     while(placed.Count>0)MovePart(root,stage,placed.Pop());
     while(saved.Count>0)MovePart(old,root,saved.Pop());
     throw;
   }
   if(saved.Count==0)Directory.Delete(old);
   else {
     // Keep rollback files outside the installation directory, without deleting user data.
     try{
       var archive=Path.Combine(Path.GetDirectoryName(root),"Branchport-rollback-"+Guid.NewGuid().ToString("N"));
       Directory.Move(old,archive);
     }catch(IOException){}catch(UnauthorizedAccessException){}
   }
 }
 static int Main(string[] a){
   try{
     if(a.Length==6&&a[0]=="/upgrade"){Upgrade(a);return 0;}
     if(a.Length==1&&a[0]=="git")return Git();
     if(a.Length==2&&a[0]=="remove-check"){
       string root=Path.GetFullPath(a[1]);
       for(var dir=new DirectoryInfo(root);dir!=null;dir=dir.Parent)
         if((dir.Attributes&FileAttributes.ReparsePoint)!=0)
           throw new IOException("Removal stopped because the installation path contains a link.");
       var pending=new System.Collections.Generic.Stack<DirectoryInfo>();
       pending.Push(new DirectoryInfo(root));
       while(pending.Count>0)
         foreach(var item in pending.Pop().EnumerateFileSystemInfos()){
           if((item.Attributes&FileAttributes.ReparsePoint)!=0)
             throw new IOException("Removal stopped because the installation contains a link.");
           if(item is DirectoryInfo)pending.Push((DirectoryInfo)item);
         }
       return 0;
     }
     if(a.Length==4&&a[0]=="check"){Check(a[1],a[2]=="1",long.Parse(a[3]));return 0;}
     if(a.Length==3&&a[0]=="commit"){Commit(a[1],a[2]);return 0;}
     if(a.Length==3&&a[0]=="elevate"&&System.Text.RegularExpressions.Regex.IsMatch(a[2],@"^/S /shared=[01]{2}$")){
       using(var p=Process.Start(new ProcessStartInfo(a[1],a[2]){UseShellExecute=true,Verb="runas"})){
         p.WaitForExit();return p.ExitCode;
       }
     }
     if(a.Length==1&&a[0]=="busy"){
       foreach(string name in new[]{"desktop.lock","app.lock"}){
         string f=Path.Combine(local,"Branchport",name);
         if(!File.Exists(f))continue;
         try{
           using(var reader=new StreamReader(File.Open(f,FileMode.Open,FileAccess.Read,FileShare.ReadWrite|FileShare.Delete))){
             int id;
             if(!int.TryParse(reader.ReadLine(),out id))continue;
             using(var proc=Process.GetProcessById(id)){
               if(Same(proc.ProcessName,"Branchport")){
                 Console.WriteLine(proc.MainModule.FileName);
                 return 1;
               }
             }
           }
         }catch(ArgumentException){}catch(InvalidOperationException){}
       }
       return 0;
     }
   }catch(Exception e){Console.WriteLine(e.Message);return 1;}
   return 2;
 }
}
