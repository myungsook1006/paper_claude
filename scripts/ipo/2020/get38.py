import subprocess,sys,os,time
def get38(url,out):
    if os.path.exists(out) and os.path.getsize(out)>5000: return open(out,'rb').read().decode('euc-kr','ignore')
    for i in range(4):
        r=subprocess.run(['curl','-s','-m','60','--ciphers','DEFAULT@SECLEVEL=0','-A','Mozilla/5.0','-o',out,url])
        if r.returncode==0 and os.path.exists(out) and os.path.getsize(out)>5000: break
        time.sleep(3*(i+1))
    time.sleep(0.7)
    return open(out,'rb').read().decode('euc-kr','ignore')
