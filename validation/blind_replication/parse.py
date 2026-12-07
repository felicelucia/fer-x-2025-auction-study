import re, json, sys, collections
from pathlib import Path
import subprocess
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

def num(s): return float(s.replace('.','').replace(',','.'))
def parse(t):
    pdf=ROOT/'sources'/'gse_rankings'/f'Graduatoria_DM_FERXtransitorio_PC_FTV_2025_Tab{t}.pdf'
    pages=subprocess.run(['pdftotext','-layout',str(pdf),'-'],capture_output=True,text=True,check=True).stdout.split('\f')
    rows=[]; hdr=None
    for pg in pages:
        L=pg.split('\n')
        for i,s in enumerate(L):
            if 'Offerta di riduzione' in s:
                hdr=[x.start() for x in re.finditer(r'Offerta di riduzione|Rimozione integrale|potenziamento su|Impianti realizzati|Sottoscrizione|completamento della',s)]
            m=re.match(r'^\s*(\d+)\s+(FER\d{6})\s',s)
            if not m: continue
            off,am,rif,ido,ppa,dat=hdr
            bins=[('amianto',am,rif),('rifacimento',rif,ido),('idonee',ido,ido+46),('accumulo',ido+46,ppa),('ppa',ppa,dat)]
            pm=re.search(r'(\d{1,3},\d{3})%',s)
            dm=re.search(r'(\d{1,2})/(\d{1,2})/(\d{2})\s+(\d{1,2})\.(\d{2})',s)
            tail=re.findall(r'(\d{1,3}(?:\.\d{3})*,\d{3})',s[dm.end():])
            assert len(tail)==3,(t,s)
            crit={}
            for mm in re.finditer(r'\b(SI|NO)\b',s[:dm.start()]):
                if mm.start()<pm.end(): continue
                c=[b for b,a,z in bins if a-3<=mm.start()<z-3]
                assert len(c)==1,(t,mm.start(),hdr,s)
                assert c[0] not in crit
                crit[c[0]]=mm.group()
            d,mo,y,h,mi=map(int,dm.groups())
            # neighbouring wrapped-text lines (for audit only)
            wrap=[L[j].strip() for j in (i-1,i+1) if 0<=j<len(L) and L[j].strip() and not re.match(r'^\s*\d+\s+FER',L[j])]
            rows.append(dict(table=t,pos=int(m.group(1)),code=m.group(2),r=float(pm.group(1).replace(',','.')),
                 crit=crit,dt=(2000+y,mo,d,h,mi),pn=num(tail[0]),pcum=num(tail[1]),q=num(tail[2]),wrap=wrap,line=s))
    return rows
if __name__=='__main__':
    allr={}
    for t in 'ABCD':
        R=parse(t); allr[t]=R
        pos=[r['pos'] for r in R]
        print(t,'rows',len(R),'pos 1..N contiguous',pos==list(range(1,len(R)+1)),
              'sum q kW %.3f'%sum(r['q'] for r in R),'sum Pn %.3f'%sum(r['pn'] for r in R),
              'ncrit',collections.Counter(len(r['crit']) for r in R),
              'wrapped',sum(1 for r in R if r['wrap']))
    json.dump(allr,open(HERE/'tables.json','w'))
