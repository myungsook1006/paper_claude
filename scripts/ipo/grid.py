import re
import lxml.html
def clean(t): return re.sub(r'\s+',' ',t).strip()
def table_grid(tbl):
    grid={}; maxc=0; rows=tbl.xpath('.//tr')
    for r,tr in enumerate(rows):
        c=0
        for cell in tr:
            if not isinstance(cell.tag,str) or cell.tag.lower() not in('td','th','te','tu'): continue
            while (r,c) in grid: c+=1
            rs=int(cell.get('rowspan','1') or 1); cs=int(cell.get('colspan','1') or 1)
            v=clean(cell.text_content())
            for i in range(rs):
                for j in range(cs): grid[(r+i,c+j)]=v
            c+=cs; maxc=max(maxc,c)
    nr=len(rows)
    return [[grid.get((r,c),'') for c in range(maxc)] for r in range(nr)]
def tables_after(src,pos,n=1):
    """return n tables starting after char pos (raw string)"""
    out=[];p=pos
    for _ in range(n):
        a=src.lower().find('<table',p); b=src.lower().find('</table>',a)+8
        frag=src[a:b]
        out.append(table_grid(lxml.html.fragment_fromstring(frag)))
        p=b
    return out,p
