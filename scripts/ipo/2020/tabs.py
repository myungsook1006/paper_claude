import re,sys,lxml.html
sys.path.insert(0,'/tmp/w/s'); from grid import table_grid,clean
def plain(x): 
    x=re.sub(r'<[^>]+>',' ',x).replace('&cr;',' ').replace('&nbsp;',' ').replace('&amp;','&')
    return re.sub(r'\s+',' ',x).strip()
def index(s):
    low=s.lower(); out=[]; p=0; prev_end=0
    while True:
        a=low.find('<table',p)
        if a<0: break
        b=low.find('</table>',a); 
        if b<0: break
        b+=8
        try: g=table_grid(lxml.html.fragment_fromstring(s[a:b]))
        except Exception: g=[]
        before=plain(s[max(prev_end,a-3000):a])[-300:]
        out.append(dict(pos=a,before=before,grid=g))
        p=b; prev_end=b
    return out
