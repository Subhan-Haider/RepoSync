using System;
using System.IO;
using System.Linq;
using System.IO.Compression;
using System.Diagnostics;
using System.Windows.Forms;
using Microsoft.Win32;
using System.Reflection;
[assembly:AssemblyVersion("BUILD_NUMBER.0")]
[assembly:AssemblyInformationalVersion("VERSION_TEXT")]
[assembly:AssemblyProduct("Branchport")]
partial class Setup {
 static string home=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"Programs","Branchport");
 static string key=@"Software\Microsoft\Windows\CurrentVersion\Uninstall\Branchport";
 static string exe=Path.Combine(home,"Branchport.exe");
 static string quote(string s){return "\""+s+"\"";}
 static bool haveGit(){
   return new[]{Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles),Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"Programs")}.Any(root=>
     File.Exists(Path.Combine(root,"Git","cmd","git.exe")) &&
     File.Exists(Path.Combine(root,"Git","mingw64","bin","git-credential-manager.exe")));
 }
 static void links(bool delete){
   foreach(var root in new[]{Environment.SpecialFolder.DesktopDirectory,Environment.SpecialFolder.Programs}){
     string p=Path.Combine(Environment.GetFolderPath(root),"Branchport.lnk");
     if(delete){File.Delete(p);continue;}
     dynamic shell=Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
     dynamic link=shell.CreateShortcut(p);
     link.TargetPath=exe;link.WorkingDirectory=home;link.Save();
   }
 }
 [STAThread] static void Main(string[] args){
 try{
   if(args.Length==5 && args[0]=="/upgrade"){Upgrade(args);return;}
   bool remove=args.Contains("/remove"),test=args.Contains("/extract");
   if(test)home=Path.GetFullPath(args[1]);
   if(!test){
    if(MessageBox.Show(remove?"Remove Branchport? Your library, backups and repositories will stay in place.":"Install or update Branchport VERSION_TEXT for your account?\n"+home+"\nRequires Git for Windows with Credential Manager.","Branchport",MessageBoxButtons.OKCancel)!=DialogResult.OK)return;
    if(Process.GetProcessesByName("Branchport").Length>0)throw new Exception("Quit Branchport from the tray first.");
   }
   var self=Application.ExecutablePath;
   var list=Path.Combine(home,"installed.files");
   if(Directory.Exists(home) && !File.Exists(list))throw new Exception("Installation folder already exists and is unmanaged.");
   if(remove){
    if(!File.Exists(list))return;
    foreach(string file in File.ReadAllLines(list)){
      var p=Path.GetFullPath(Path.Combine(home,file));
      if(p.StartsWith(home+"\\",StringComparison.OrdinalIgnoreCase))File.Delete(p);
    }
    links(true);
    Registry.CurrentUser.DeleteSubKeyTree(key,false);
    using(var run=Registry.CurrentUser.OpenSubKey(@"Software\Microsoft\Windows\CurrentVersion\Run",true))if(run!=null)run.DeleteValue("Branchport",false);
    File.Delete(list);
    var info=new ProcessStartInfo("powershell.exe","-NoProfile -NonInteractive -Command \"Start-Sleep -Seconds 2; Remove-Item -LiteralPath ($env:LOCALAPPDATA + '\\Programs\\Branchport\\Setup.exe'); Get-ChildItem -LiteralPath ($env:LOCALAPPDATA + '\\Programs\\Branchport') -Directory -Recurse | Sort-Object FullName -Descending | Where-Object { -not (Get-ChildItem -LiteralPath $_.FullName -Force) } | Remove-Item; if (-not (Get-ChildItem -LiteralPath ($env:LOCALAPPDATA + '\\Programs\\Branchport') -Force)) { Remove-Item -LiteralPath ($env:LOCALAPPDATA + '\\Programs\\Branchport') }\"");
    info.CreateNoWindow=true;info.UseShellExecute=false;Process.Start(info);return;
   }
   if(!test && !haveGit()){
     if(MessageBox.Show("Install Git for Windows and Credential Manager through Windows Package Manager? This requires internet access.","Git required",MessageBoxButtons.YesNo)!=DialogResult.Yes)return;
     string winget=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"Microsoft","WindowsApps","winget.exe");
     var git=Process.Start(winget,"install --id Git.Git --exact --source winget");
     git.WaitForExit();
     if(!haveGit())throw new Exception("Install Git for Windows with Credential Manager into the default location, then retry.");
   }
   Directory.CreateDirectory(home);
   using(var zip=new ZipArchive(Assembly.GetExecutingAssembly().GetManifestResourceStream("package"))){
    foreach(var entry in zip.Entries){
      var p=Path.GetFullPath(Path.Combine(home,entry.FullName));
      if(!p.StartsWith(home+"\\"))throw new Exception("Invalid package path");
      Directory.CreateDirectory(Path.GetDirectoryName(p));
      entry.ExtractToFile(p,true);
    }
    File.WriteAllLines(list,zip.Entries.Select(e=>e.FullName));
   }
   if(test)return;
   var setup=Path.Combine(home,"Setup.exe");
   if(self!=setup)File.Copy(self,setup,true);
   links(false);
   using(var reg=Registry.CurrentUser.CreateSubKey(key)){
     reg.SetValue("DisplayName","Branchport");
     reg.SetValue("DisplayVersion","VERSION_TEXT");
     reg.SetValue("DisplayIcon",exe);
     reg.SetValue("UninstallString",quote(setup)+" /remove");
   }
   Process.Start(exe);
 }catch(Exception e){if(args.Contains("/extract"))throw;MessageBox.Show(e.Message,"Branchport");}
 }
}

