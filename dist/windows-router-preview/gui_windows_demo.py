"""CTXVYR R192 synthetic Windows demo GUI; separate from the pinned CLI kit."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import platform
import queue
import subprocess
import sys
import tempfile
import threading
import tkinter as tk
from tkinter import filedialog, ttk
import zipfile

DEMO_SHA='8c2e1fb2382112e3cef7b8aa705b43965ee533eb547f43886bf5aca9b2b4ad11'
R192_SHA='4eddd6b22ed595b226138b8f592c70abebcf4b4510d4db0f45e357b12985dba6'
MEMBERS=frozenset(('LICENSE','README.md','SHA256SUMS.txt','demo_windows.py',
    'windows-integrated-router-evidence.json','windows_path_policy.py',
    'windows_handle_probe.py','windows_acl_probe.py','windows_acl_policy.py',
    'windows_identity.py','windows_named_pipe.py','windows_ipc_frame.py',
    'windows_framed_pipe.py','windows_session_supervisor.py','windows_job_object.py',
    'test_real_router_r192.py','windows_router_launcher.py','windows_router_worker.py',
    'test_windows_router_worker.py'))
MODES=('lookup','verify-correct','verify-incorrect')
TEXT={
 'en':{'title':'CTXVYR R192 | Windows demo','notice':'Synthetic data only. Not a production product or sandbox.',
       'demo':'Verified demo ZIP','archive':'Original R192 ZIP','browse':'Browse...',
       'lookup':'Retrieve context','verify-correct':'Verify correct answer',
       'verify-incorrect':'Reject invented answer','idle':'Select both original archives.',
       'running':'Verifying archives and running the local worker...',
       'accepted':'PASS - expected data accepted',
       'rejected':'PASS - invented value refused as expected',
       'failed':'FAILED or refused. Check the archives, Python and trusted directory.',
       'integrity':'Synthetic SQLite journal unchanged; no action authorized.',
       'detail':'Technical result (JSON)'},
 'fr':{'title':'CTXVYR R192 | Démonstration Windows','notice':'Données synthétiques uniquement. Ni produit de production ni bac à sable.',
       'demo':'ZIP de démonstration vérifié','archive':'ZIP R192 original','browse':'Parcourir...',
       'lookup':'Récupérer le contexte','verify-correct':'Vérifier une réponse correcte',
       'verify-incorrect':'Refuser une valeur inventée','idle':'Sélectionnez les deux archives originales.',
       'running':'Vérification des archives et exécution du processus local...',
       'accepted':'RÉUSSI - données attendues acceptées',
       'rejected':'RÉUSSI - valeur inventée refusée comme prévu',
       'failed':'ÉCHEC ou refus. Vérifiez les archives, Python et le dossier de confiance.',
       'integrity':'Journal SQLite synthétique inchangé ; aucune action autorisée.',
       'detail':'Résultat technique (JSON)'}
}

def pinned_bytes(path,size,digest):
    p=Path(path)
    if not p.is_absolute() or p.is_symlink() or not p.is_file():
        raise ValueError('absolute regular archive path required')
    with p.open('rb') as stream:
        data=stream.read(size+1)
    if len(data)!=size or hashlib.sha256(data).hexdigest()!=digest:
        raise ValueError('archive digest mismatch')
    return data

def stage(demo,archive,root):
    d=pinned_bytes(demo,33020,DEMO_SHA)
    r=pinned_bytes(archive,372858,R192_SHA)
    with zipfile.ZipFile(io.BytesIO(d)) as z:
        infos=z.infolist()
        if len(infos)!=len(MEMBERS) or {i.filename for i in infos}!=MEMBERS:
            raise ValueError('unexpected archive members')
        if sum(i.file_size for i in infos)>1024*1024:
            raise ValueError('archive size limit')
        for i in infos:
            if i.is_dir() or i.flag_bits&1 or i.file_size>1024*1024:
                raise ValueError('unsupported archive member')
            with (root/i.filename).open('xb') as stream:
                stream.write(z.read(i))
    with (root/'R192.zip').open('xb') as stream:
        stream.write(r)

def expected(mode):
    row={'key':'region','status':'available','value':'Quebec'}
    if mode=='lookup':
        response={'results':[row,{'key':'budget','status':'available','value':'synthetic-only'},
                    {'key':'absent','status':'missing','value':None}],'action_authorized':False}
    elif mode=='verify-correct':
        response={'results':[row],'action_authorized':False}
    else:
        response=None
    return {'demo':mode,'full_windows_qualification':False,
            'job_limits':{'active_process_limit':1,'job_memory_bytes':268435456,
                          'kill_on_close':True,'sandbox_verified':False},
            'result':{'action_authorized':False,'journal_unchanged':True,
                      'response':response,'status':'accepted' if response is not None else 'rejected'},
            'synthetic_only':True}

def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out: raise ValueError('duplicate response key')
        out[k]=v
    return out

def validate_output(raw,mode):
    if len(raw)>8192:
        raise ValueError('oversized output')
    value=json.loads(raw.decode('utf-8'),object_pairs_hook=unique)
    # Compare serialized forms so boolean/integer substitutions cannot match.
    if json.dumps(value,sort_keys=True,allow_nan=False)!=json.dumps(expected(mode),sort_keys=True,allow_nan=False):
        raise ValueError('unexpected result')
    return value

def run_demo(demo,archive,mode):
    if mode not in MODES:
        raise ValueError('unsupported demo')
    if (sys.platform!='win32' or sys.version_info[:2]!=(3,13) or sys.maxsize<=2**32
            or platform.machine().upper() not in ('AMD64','X86_64')
            or platform.python_implementation()!='CPython'):
        raise ValueError('native CPython 3.13 x64 required')
    # New private-by-convention temporary directory; trusted TEMP and operator
    # remain prerequisites. No network, installer, arbitrary code or user data.
    with tempfile.TemporaryDirectory(prefix='ctxvyr-gui-') as tmp:
        root=Path(tmp).resolve()
        stage(demo,archive,root)
        result=subprocess.run([sys.executable,'-I','-B',str(root/'demo_windows.py'),mode],
            cwd=root,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
            timeout=35,creationflags=subprocess.CREATE_NO_WINDOW,check=False)
        if result.returncode!=0:
            raise ValueError('demo process failed')
        return validate_output(result.stdout,mode)

class App:
    def __init__(self,root,lang='fr',runner=run_demo):
        self.root,self.runner=root,runner
        self.t=TEXT[lang]
        self.busy=False
        self.results=queue.Queue()
        self.last_result=None
        self.paths=[tk.StringVar(),tk.StringVar()]
        self.status=tk.StringVar(value=self.t['idle'])
        root.title(self.t['title'])
        root.minsize(650,410)
        panel=ttk.Frame(root,padding=18)
        panel.pack(fill='both',expand=True)
        panel.columnconfigure(1,weight=1)
        ttk.Label(panel,text=self.t['title'],font=('TkDefaultFont',16,'bold')).grid(row=0,column=0,columnspan=3,sticky='w')
        ttk.Label(panel,text=self.t['notice'],wraplength=600).grid(row=1,column=0,columnspan=3,sticky='w',pady=(5,18))
        self.inputs=[]
        for i,key in enumerate(('demo','archive')):
            ttk.Label(panel,text=self.t[key]).grid(row=i+2,column=0,sticky='w',padx=(0,8),pady=4)
            entry=ttk.Entry(panel,textvariable=self.paths[i])
            entry.grid(row=i+2,column=1,sticky='ew',pady=4)
            browse=ttk.Button(panel,text=self.t['browse'],command=lambda n=i:self.browse(n))
            browse.grid(row=i+2,column=2,padx=(8,0))
            self.inputs.extend((entry,browse))
        actions=ttk.Frame(panel)
        actions.grid(row=4,column=0,columnspan=3,sticky='ew',pady=16)
        self.buttons={}
        for mode in MODES:
            button=ttk.Button(actions,text=self.t[mode],command=lambda m=mode:self.start(m))
            button.pack(side='left',padx=(0,5))
            self.buttons[mode]=button
        self.progress=ttk.Progressbar(panel,mode='indeterminate')
        self.progress.grid(row=5,column=0,columnspan=3,sticky='ew')
        ttk.Label(panel,textvariable=self.status,wraplength=600).grid(row=6,column=0,columnspan=3,sticky='w',pady=10)
        ttk.Label(panel,text=self.t['detail']).grid(row=7,column=0,columnspan=3,sticky='w')
        self.output=tk.Text(panel,height=10,wrap='word',state='disabled')
        self.output.grid(row=8,column=0,columnspan=3,sticky='nsew')
        panel.rowconfigure(8,weight=1)
        root.protocol('WM_DELETE_WINDOW',self.close)

    def browse(self,i):
        if self.busy: return
        chosen=filedialog.askopenfilename(parent=self.root,filetypes=[('ZIP','*.zip')])
        if chosen: self.paths[i].set(chosen)

    def set_busy(self,busy):
        self.busy=busy
        for widget in [*self.inputs,*self.buttons.values()]:
            widget.configure(state='disabled' if busy else 'normal')
        if busy: self.progress.start(15)
        else: self.progress.stop()

    def display(self,text):
        self.output.configure(state='normal')
        self.output.delete('1.0','end')
        self.output.insert('1.0',text)
        self.output.configure(state='disabled')

    def start(self,mode):
        if self.busy: return
        paths=[v.get() for v in self.paths]
        if not all(paths):
            self.status.set(self.t['idle'])
            return
        self.last_result=None
        self.display('')
        self.status.set(self.t['running'])
        self.set_busy(True)
        def task():
            try: self.results.put((True,self.runner(*paths,mode)))
            except Exception: self.results.put((False,None))
        threading.Thread(target=task,daemon=True).start()
        self.root.after(30,self.poll)

    def poll(self):
        try: ok,result=self.results.get_nowait()
        except queue.Empty:
            self.root.after(30,self.poll)
            return
        self.set_busy(False)
        if not ok:
            self.status.set(self.t['failed'])
            return
        self.last_result=result
        self.status.set(self.t[result['result']['status']]+'\n'+self.t['integrity'])
        self.display(json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True))

    def close(self):
        if not self.busy: self.root.destroy()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--lang',choices=('fr','en'),default='fr')
    args=p.parse_args()
    root=tk.Tk()
    App(root,args.lang)
    root.mainloop()

if __name__=='__main__':
    main()
