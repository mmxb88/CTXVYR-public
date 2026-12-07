// CTXVYR experimental Windows Forms launcher. MIT.
using System;
using System.IO;
using System.IO.Compression;
using System.Net;
using System.Net.Http;
using System.Security.Cryptography;
using System.Diagnostics;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;
using System.Drawing;

namespace Ctxvyr {
 public sealed class Bootstrap {
  sealed class Spec {
   public string Name, Url, Hash; public long Size;
   public Spec(string n,string u,string h,long s){Name=n;Url=u;Hash=h;Size=s;}
  }
  static readonly Spec[] Specs={
   new Spec("python-3.13.17-amd64.zip","https://www.python.org/ftp/python/3.13.17/python-3.13.17-amd64.zip","b26ca4b4ee51e157836049934d2b8eabd55939be296f3130254251b6df96ec2f",31162518),
   new Spec("CTXVYR-R192-Windows-Quick-Demo.zip","https://raw.githubusercontent.com/mmxb88/CTXVYR-public/0e407fb8ba94170133d15e6b9672688c938b8795/dist/windows-quick-demo/CTXVYR-R192-Windows-Quick-Demo.zip","b61dfa34a7126fb18a569b1eab0cf038163848071fdb007421ba4235271a5a07",399458)
  };
  readonly string root,cache;
  public Bootstrap(string directory){root=Path.GetFullPath(directory);cache=Path.Combine(root,"cache");}
  static void Ordinary(string path,bool directory){
   var a=File.GetAttributes(path);
   if((a&FileAttributes.ReparsePoint)!=0 || ((a&FileAttributes.Directory)!=0)!=directory)throw new IOException("Unexpected file type or reparse point.");
  }
  static bool Exists(string path){
   try{File.GetAttributes(path);return true;}
   catch(FileNotFoundException){return false;}
   catch(DirectoryNotFoundException){return false;}
  }
  static FileStream Verified(string path,Spec spec){
   Ordinary(path,false);
   var s=new FileStream(path,FileMode.Open,FileAccess.Read,FileShare.Read);
   try{
    using(var sha=SHA256.Create()){
     if(s.Length!=spec.Size || !String.Equals(BitConverter.ToString(sha.ComputeHash(s)).Replace("-",""),spec.Hash,StringComparison.OrdinalIgnoreCase))
      throw new IOException("Integrity check failed: "+spec.Name);
    }
    s.Position=0;return s;
   }catch{s.Dispose();throw;}
  }
  public static string NetworkDiagnostic(string host,Exception error){
   string result="HTTPS "+host;
   for(Exception e=error;e!=null;e=e.InnerException){
    result+=" | "+e.GetType().Name+" (0x"+e.HResult.ToString("X8")+")";
    var web=e as WebException;
    if(web!=null)result+=": "+web.Status;
    var socket=e as System.Net.Sockets.SocketException;
    if(socket!=null)result+=": "+socket.SocketErrorCode;
   }
   return result;
  }
  public static void ConfigureNetwork(){
   // Local process setting only. Require TLS 1.2 for the fixed endpoints;
   // no legacy protocol fallback or certificate-validation override.
   ServicePointManager.SecurityProtocol=SecurityProtocolType.Tls12;
  }
  static void Download(Spec spec,string path,Action<string> report){
   string temp=path+".partial-"+Guid.NewGuid().ToString("N");
   try{
    ConfigureNetwork();
    report("DOWNLOAD "+spec.Name);
    using(var handler=new HttpClientHandler{AllowAutoRedirect=false})
    using(var client=new HttpClient(handler))
    using(var cancel=new CancellationTokenSource(TimeSpan.FromSeconds(120)))
    using(var response=client.GetAsync(spec.Url,HttpCompletionOption.ResponseHeadersRead,cancel.Token).GetAwaiter().GetResult()){
     if(response.StatusCode!=HttpStatusCode.OK || (response.Content.Headers.ContentLength.HasValue && response.Content.Headers.ContentLength.Value!=spec.Size))throw new IOException("Unexpected HTTP response from "+new Uri(spec.Url).Host+" (status "+(int)response.StatusCode+").");
     using(var input=response.Content.ReadAsStreamAsync().GetAwaiter().GetResult())
     using(var output=new FileStream(temp,FileMode.CreateNew,FileAccess.Write,FileShare.None)){
      byte[] buffer=new byte[65536];long total=0;int n;
      while((n=input.ReadAsync(buffer,0,buffer.Length,cancel.Token).GetAwaiter().GetResult())!=0){
       total+=n;if(total>spec.Size)throw new IOException("Download size exceeded.");
       output.Write(buffer,0,n);
      }
     }
    }
    using(Verified(temp,spec)){}
    File.Move(temp,path);
   }catch(HttpRequestException e){throw new IOException(NetworkDiagnostic(new Uri(spec.Url).Host,e),e);}
   catch(OperationCanceledException e){throw new IOException(NetworkDiagnostic(new Uri(spec.Url).Host,e),e);}
   catch(WebException e){throw new IOException(NetworkDiagnostic(new Uri(spec.Url).Host,e),e);}
   finally{if(File.Exists(temp))File.Delete(temp);}
  }
  public bool NeedsDownload(){
   Ordinary(root,true);
   if(Exists(cache))Ordinary(cache,true);
   bool missing=false;
   foreach(var spec in Specs){
    string path=Path.Combine(cache,spec.Name);
    if(Exists(path)){using(Verified(path,spec)){}}
    else missing=true;
   }
   return missing;
  }
  static void Extract(FileStream stream,string target){
   using(var zip=new ZipArchive(stream,ZipArchiveMode.Read,true)){
    if(zip.Entries.Count>20000)throw new IOException("Archive entry limit.");
    long total=0;
    foreach(var e in zip.Entries){total+=e.Length;if(total>350L*1024*1024)throw new IOException("Archive expansion limit.");}
    zip.ExtractToDirectory(target);
   }
  }
  public void Run(bool consent,bool offline,string lang,string mode,Action<string> report){
   if(!Environment.Is64BitProcess||Environment.OSVersion.Platform!=PlatformID.Win32NT)throw new IOException("Windows x64 required.");
   if(lang!="fr"&&lang!="en")throw new ArgumentException("Language");
   if(mode!="gui"&&mode!="check"&&mode!="selftest")throw new ArgumentException("Mode");
   bool missing=NeedsDownload();
   if(missing&&(offline||!consent))throw new IOException(offline?"Offline cache incomplete":"Consent absent");
   if(missing){
    Directory.CreateDirectory(cache);Ordinary(cache,true);
    foreach(var spec in Specs){
     string path=Path.Combine(cache,spec.Name);
     if(!Exists(path))Download(spec,path,report);
    }
   }
   string work=Path.Combine(root,"work-"+Guid.NewGuid().ToString("N"));
   if(Exists(work))throw new IOException("Work directory exists");
   Directory.CreateDirectory(work);
   try{
    string runtime=Path.Combine(work,"runtime"),kit=Path.Combine(work,"kit");
    using(var a=Verified(Path.Combine(cache,Specs[0].Name),Specs[0]))
    using(var b=Verified(Path.Combine(cache,Specs[1].Name),Specs[1])){
     report("CACHE_VERIFIED");Extract(a,runtime);Extract(b,kit);
    }
    string exe=Path.Combine(runtime,"python.exe");Ordinary(exe,false);
    string args="-I -B \""+Path.Combine(kit,"launch.py")+"\" --lang "+lang;
    if(mode=="check")args+=" --check";
    if(mode=="selftest"){
     string test=Path.Combine(work,"selftest.py");
     File.WriteAllText(test,SelfTest.Source);
     args="-I -B \""+test+"\" \""+kit+"\" \""+runtime+"\" "+lang;
    }
    var psi=new ProcessStartInfo(exe,args){UseShellExecute=false,CreateNoWindow=true,WorkingDirectory=kit,RedirectStandardOutput=true,RedirectStandardError=true};
    string win=Environment.GetFolderPath(Environment.SpecialFolder.Windows);
    psi.EnvironmentVariables["PATH"]=Path.Combine(win,"System32")+";"+win;
    foreach(string n in new[]{"PYTHONHOME","PYTHONPATH","TCL_LIBRARY","TK_LIBRARY","PYTHONUSERBASE","VIRTUAL_ENV"})psi.EnvironmentVariables.Remove(n);
    using(var p=Process.Start(psi)){
     var output=p.StandardOutput.ReadToEndAsync();var error=p.StandardError.ReadToEndAsync();
     if(mode=="gui"){p.WaitForExit();}
     else if(!p.WaitForExit(180000)){p.Kill();p.WaitForExit();throw new IOException("Diagnostic deadline");}
     Task.WaitAll(output,error);
     if(p.ExitCode!=0)throw new IOException("Local demo failed (exit "+p.ExitCode+").");
     if(mode!="gui")report(output.Result.Trim());
    }
   }finally{Directory.Delete(work,true);}
  }
 }
 public static class SelfTest {
  public const string Source=@"import pathlib,sys,time,tkinter as tk
rootpath=pathlib.Path(sys.argv[1]).resolve()
runtime=pathlib.Path(sys.argv[2]).resolve()
assert pathlib.Path(sys.executable).resolve().parent==runtime
assert pathlib.Path(tk.__file__).resolve().is_relative_to(runtime)
sys.path.insert(0,str(rootpath))
import launch
root=tk.Tk()
root.withdraw()
try:
    app=launch.build_app(root,sys.argv[3])
    for mode in ('lookup','verify-correct','verify-incorrect'):
        app.buttons[mode].invoke()
        deadline=time.monotonic()+45
        while app.busy and time.monotonic()<deadline:
            root.update()
            time.sleep(.02)
        assert not app.busy and app.last_result is not None
        r=app.last_result['result']
        assert r['status']==('rejected' if mode=='verify-incorrect' else 'accepted')
        assert r['journal_unchanged'] is True and r['action_authorized'] is False
        print('BOOTSTRAP_REAL '+mode,flush=True)
finally:
    root.destroy()";
 }
 public sealed class LauncherForm:Form {
  public readonly Button StartButton=new Button(), OfflineButton=new Button();
  public readonly ComboBox Language=new ComboBox();
  public readonly Label Status=new Label(),Notice=new Label();
  public readonly ProgressBar Progress=new ProgressBar();
  readonly Bootstrap bootstrap;bool busy;
  public LauncherForm(Bootstrap b){
   bootstrap=b;Text="CTXVYR | Windows Quick Demo - network fix 1";ClientSize=new Size(620,275);MinimumSize=new Size(636,314);
   Font=new Font("Segoe UI",10);BackColor=Color.White;
   var title=new Label{Text="CTXVYR",Font=new Font("Segoe UI",24,FontStyle.Bold),Location=new Point(24,18),AutoSize=true,ForeColor=Color.FromArgb(30,42,54)};
   Language.Items.AddRange(new object[]{"Français","English"});Language.DropDownStyle=ComboBoxStyle.DropDownList;Language.Location=new Point(450,24);Language.Width=145;
   Notice.SetBounds(24,76,570,65);Status.SetBounds(24,151,570,42);Progress.SetBounds(24,198,570,6);
   StartButton.SetBounds(24,222,290,35);OfflineButton.SetBounds(326,222,268,35);
   Controls.AddRange(new Control[]{title,Language,Notice,Status,Progress,StartButton,OfflineButton});
   Language.SelectedIndexChanged+=(s,e)=>Translate();Language.SelectedIndex=0;
   StartButton.Click+=(s,e)=>Begin(false);OfflineButton.Click+=(s,e)=>Begin(true);
   FormClosing+=(s,e)=>{if(busy)e.Cancel=true;};
  }
  bool Fr{get{return Language.SelectedIndex==0;}}
  void Translate(){
   Notice.Text=Fr?"Démonstration synthétique. Au premier lancement : 31,6 Mo depuis Python.org et GitHub, avec votre accord.":"Synthetic demonstration. First launch: 31.6 MB from Python.org and GitHub, with your consent.";
   StartButton.Text=Fr?"Préparer et ouvrir":"Prepare and open";OfflineButton.Text=Fr?"Ouvrir hors ligne":"Open offline";
   Status.Text=Fr?"Prêt. Aucun téléchargement sans accord.":"Ready. No download without consent.";
  }
  async void Begin(bool offline){
   if(busy)return;
   bool fr=Fr;busy=true;StartButton.Enabled=OfflineButton.Enabled=Language.Enabled=false;
   Progress.Style=ProgressBarStyle.Marquee;
   try{
    Status.Text=fr?"Vérification du cache...":"Checking cache...";
    bool missing=await Task.Run(()=>bootstrap.NeedsDownload());
    bool consent=false;
    if(missing&&!offline){
     consent=MessageBox.Show(this,fr?"Autoriser les téléchargements manquants depuis Python.org et GitHub (31,6 Mo maximum) ?":"Allow missing downloads from Python.org and GitHub (31.6 MB maximum)?","CTXVYR",MessageBoxButtons.YesNo,MessageBoxIcon.Question,MessageBoxDefaultButton.Button2)==DialogResult.Yes;
     if(!consent){Status.Text=fr?"Annulé. Aucun téléchargement.":"Cancelled. No download.";return;}
    }
    Status.Text=fr?"Préparation et lancement...":"Preparing and launching...";
    await Task.Run(()=>bootstrap.Run(consent,offline,fr?"fr":"en","gui",s=>{}));
    Status.Text=fr?"Démonstration terminée.":"Demonstration closed.";
   }catch(Exception e){Status.Text=fr?"Échec ou refus.":"Failed or refused.";MessageBox.Show(this,e.Message+"\n\n"+(fr?"Si le téléchargement échoue, consultez le guide GitHub pour préparer le cache manuellement.":"If downloads fail, see the GitHub guide for manual cache preparation."),"CTXVYR",MessageBoxButtons.OK,MessageBoxIcon.Warning);}
   finally{busy=false;Progress.Style=ProgressBarStyle.Blocks;StartButton.Enabled=OfflineButton.Enabled=Language.Enabled=true;}
  }
 }
 static class Program {
  [STAThread] static void Main(){
   Application.EnableVisualStyles();Application.SetCompatibleTextRenderingDefault(false);
   Application.Run(new LauncherForm(new Bootstrap(AppDomain.CurrentDomain.BaseDirectory)));
  }
 }
}
