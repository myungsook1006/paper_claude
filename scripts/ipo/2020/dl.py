import sys,os,io,zipfile; sys.path.insert(0,'/tmp/w'); from dart import api
def doc(rc):
    d=f'/tmp/w/docs/{rc}'; f=d+'/u.xml'
    if os.path.exists(f): return open(f,encoding='utf-8').read()
    b=api('document.xml',rcept_no=rc)
    z=zipfile.ZipFile(io.BytesIO(b)); os.makedirs(d,exist_ok=True)
    parts=[]
    for n in sorted(z.namelist()):
        raw=z.read(n)
        for enc in ('utf-8','cp949','euc-kr'):
            try: t=raw.decode(enc); break
            except: pass
        else: t=raw.decode('utf-8','ignore')
        parts.append(t)
    s='\n'.join(parts); open(f,'w',encoding='utf-8').write(s); return s
