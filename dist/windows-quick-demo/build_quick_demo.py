import hashlib,json,pathlib,sys,zipfile
root=pathlib.Path(sys.argv[1]); out=pathlib.Path(sys.argv[2])
names=('launch.py','Demarrer-CTXVYR.cmd','Start-CTXVYR.cmd','README.md','LICENSE','gui_windows_demo.py','Windows-Demo.zip','R192.zip')
pins={'gui_windows_demo.py':'0a97ec4a171f7d1f3ea3505de0a88fdd375473a26127136b9022880242eeda47','Windows-Demo.zip':'8c2e1fb2382112e3cef7b8aa705b43965ee533eb547f43886bf5aca9b2b4ad11','R192.zip':'4eddd6b22ed595b226138b8f592c70abebcf4b4510d4db0f45e357b12985dba6'}
files={n:(root/n).read_bytes() for n in names}
for n,digest in pins.items(): assert hashlib.sha256(files[n]).hexdigest()==digest
files['SHA256SUMS.txt']=''.join(hashlib.sha256(files[n]).hexdigest()+'  '+n+'\n' for n in sorted(files)).encode('ascii')
with zipfile.ZipFile(out,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for n,data in sorted(files.items()):
        i=zipfile.ZipInfo(n,(1980,1,1,0,0,0));i.create_system=3;i.external_attr=0o100644<<16;i.compress_type=zipfile.ZIP_DEFLATED
        z.writestr(i,data,compresslevel=9)
with zipfile.ZipFile(out) as z:
    assert z.testzip() is None and sorted(z.namelist())==sorted(files)
    for n,d in files.items(): assert z.read(n)==d
print('PACKAGE_BUILD',json.dumps({'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'bytes':out.stat().st_size,'members':len(files),'component_sha256':pins}),flush=True)
