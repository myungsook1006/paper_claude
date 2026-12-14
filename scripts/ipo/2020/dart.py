import json,urllib.request,os,time
K=os.environ['DART_API_KEY']
def get(url,tries=6):
    for i in range(tries):
        try: return urllib.request.urlopen(url,timeout=120).read()
        except Exception as e:
            print('retry',i,e); time.sleep(3*(i+1))
    raise RuntimeError(url)
def api(path,**kw):
    q='&'.join(f'{k}={v}' for k,v in kw.items())
    return get(f"https://opendart.fss.or.kr/api/{path}?crtfc_key={K}&{q}")
