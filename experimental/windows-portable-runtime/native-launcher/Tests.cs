using System;
using System.IO;
using System.Linq;
using System.Windows.Forms;
using Ctxvyr;
class Tests {
 static void Require(bool ok,string name){if(!ok)throw new Exception(name); }
 static void Refused(Action a,string message){try{a();}catch(IOException e){Require(e.Message.Contains(message),e.Message);return;}throw new Exception("Expected refusal");}
 [STAThread] static int Main(){
  string root=AppDomain.CurrentDomain.BaseDirectory;
  var b=new Bootstrap(root);var events=new System.Collections.Generic.List<string>();Action<string> report=s=>{events.Add(s);Console.WriteLine(s);};
  try{
   Bootstrap.ConfigureNetwork();
   Require(System.Net.ServicePointManager.SecurityProtocol==System.Net.SecurityProtocolType.Tls12,"TLS 1.2 only");
   string diagnostic=Bootstrap.NetworkDiagnostic("www.python.org",new System.Net.Http.HttpRequestException("hidden message",new System.Net.WebException("hidden proxy credential",System.Net.WebExceptionStatus.TrustFailure)));
   Require(diagnostic.Contains("www.python.org")&&diagnostic.Contains("TrustFailure")&&!diagnostic.Contains("hidden"),"safe diagnostic");
   Console.WriteLine("PASS TLS 1.2 and sanitized nested diagnostic");
   Refused(()=>b.Run(false,true,"fr","check",report),"Offline cache incomplete");
   Refused(()=>b.Run(false,false,"fr","check",report),"Consent absent");
   Require(!Directory.Exists(Path.Combine(root,"cache"))&&events.Count==0,"No cache/no downloads before consent");
   Console.WriteLine("PASS refusal gates");
   b.Run(true,false,"fr","check",report);
   Require(events.Count(s=>s.StartsWith("DOWNLOAD "))==2,"first launch downloads");
   Require(!Directory.GetDirectories(root,"work-*").Any(),"cleanup");
   Console.WriteLine("PASS first launch");
   events.Clear();b.Run(false,true,"en","selftest",report);
   Require(!events.Any(s=>s.StartsWith("DOWNLOAD "))&&events.Any(s=>s.Contains("BOOTSTRAP_REAL verify-incorrect")),"offline real modes");
   Require(!Directory.GetDirectories(root,"work-*").Any(),"cleanup");
   Console.WriteLine("PASS offline real modes");
   using(var f=new LauncherForm(b)){
    Require(f.StartButton.Text=="Préparer et ouvrir"&&f.OfflineButton.Enabled,"French controls");
    f.Language.SelectedIndex=1;
    Require(f.StartButton.Text=="Prepare and open"&&f.Notice.Text.Contains("31.6 MB"),"English controls");
   }
   Console.WriteLine("PASS native bilingual form");
   File.AppendAllText(Path.Combine(root,"cache","CTXVYR-R192-Windows-Quick-Demo.zip"),"tamper");
   Refused(()=>b.Run(false,true,"fr","check",report),"Integrity check failed");
   Require(!Directory.GetDirectories(root,"work-*").Any(),"no work tree on refusal");
   Console.WriteLine("PASS corrupt cache refusal");
   return 0;
  }catch(Exception e){Console.Error.WriteLine(e);return 1;}
 }
}
