"""Independent clearing of PC_FTV_2025_01 (FER X transitorio, PV).
Sources (page = printed page number):
 DM  = DM 30 dicembre 2024; RO = Regole operative transitorio 3 set 2025; BANDO = Bando PC_FTV_2025_01 (9 lug 2025, 4 pp.)
"""
import json, collections
from pathlib import Path
T=json.load(open(Path(__file__).resolve().parent/'tables.json'))

# Prices. DM All.1 Tab.1 p.23: PV 80/95/65 EUR/MWh; DM art.5 c.5 p.13 + RO A.4.2 p.27: updated by producer price index
# in each call. BANDO p.2 "Prezzi di Esercizio": PE=76,369; PES=90,689; PEI=62,050 EUR/MWh (these are used).
PE, PES, PEI = 76.369, 90.689, 62.050
# Contingents: BANDO p.2 "Contingenti di potenza": min 600, obiettivo 1.000, max 8.000 MW (= RO Tab.5 p.28)
CMIN, COBJ, CMAX = 600.0, 1000.0, 8000.0

def demand(q):
    """DM All.2 p.25 / RO A.4.2 pp.26-27: linear junction of A(0,PES) B(CMIN,PES) C(COBJ,PE) D(CMAX,PEI) E(CMAX,0).
    Returns the max demand price at quantity q (MW); None beyond CMAX (vertical segment D-E)."""
    if q <= CMIN: return PES
    if q <= COBJ: return PES + (PE-PES)*(q-CMIN)/(COBJ-CMIN)
    if q <= CMAX: return PE + (PEI-PE)*(q-COBJ)/(CMAX-COBJ)
    return None

def price(r):
    # DM art.7 c.4 p.15; RO A.4.3.6 p.35 and A.4.5 p.39; BANDO p.2: offered price = PES*(1 - % rebate). No rounding rule stated.
    return PES*(1-r/100.0)

YES=lambda r,k: r['crit'].get(k)=='SI'
def key(r):
    # Merit order: ascending price (DM art.7 c.4 p.15; RO A.4.5 p.39). Ties "a parità di ribasso percentuale" (DM art.7 c.6
    # p.15-16; RO A.4.5 p.39): a) amianto b) rifacimento in aree agricole c) aree idonee d) accumulo e) PPA>=10y
    # f) earlier completion date/time of application (RO A.4.5.1 p.42: date/time on the portal receipt).
    return (round(r['r'],3)*-1, not YES(r,'amianto'), not YES(r,'rifacimento'), not YES(r,'idonee'),
            not YES(r,'accumulo'), not YES(r,'ppa'), tuple(r['dt']))

# Eligible = offers ranked in the published graduatoria (A + C): RO A.4.5 p.39 "per le richieste di partecipazione
# risultate idonee"; B are excluded (RO A.4.6 p.42-43), D withdrew (RO A.4.7 p.43).
elig=[dict(x,qMW=x['q']/1000) for t in 'AC' for x in T[t]]   # quota (RO A.4.2 p.28 & A.2.2 p.14: "quota potenza richiesta")
offers=sorted(elig,key=key)
for o in offers: o['p']=price(o['r'])

# Art.7 c.3 DM p.15 / RO A.4.5 p.39-40: offers with price < PE must be >= COBJ*1.05, else exclude 5% of submitted power
below_PE=sum(o['qMW'] for o in offers if o['p']<PE)
below_PEI=sum(o['qMW'] for o in offers if o['p']<PEI)
tot=sum(o['qMW'] for o in offers)
print(f"5%% test: power with price<PE = {below_PE:.3f} MW vs threshold {COBJ*1.05:.1f} -> triggered={below_PE<COBJ*1.05}")
print(f"   (price<PEI: {below_PEI:.3f} MW; total eligible {tot:.3f} MW; incl. B+D {tot+sum(x['q'] for t in 'BD' for x in T[t])/1000:.3f})")
# (if triggered we would drop the highest-priced 5% of total presented power, except offers priced < PEI)

# Clearing: DM art.7 c.4 p.15; RO A.4.5 p.40. Last accepted offer = last offer whose horizontal step starts at/below the
# demand curve, i.e. p_i <= D(Q_{i-1}) (covers both intersection on horizontal step and on vertical step: in the latter the
# lower-priced offer is last accepted). Whole quota of the last offer admitted even if it overshoots (DM 7.4; RO p.40).
# Offers at same price but lower hierarchical order than the last accepted are not admitted (RO p.40).
Q=0.0; last=None
for i,o in enumerate(offers):
    d=demand(Q)
    if d is not None and o['p']<=d+1e-12:
        last=i; Q+=o['qMW']
    else: break
adm=offers[:last+1]
print(f"admitted {len(adm)} offers, {sum(o['qMW'] for o in adm):.6f} MW; last accepted {adm[-1]['code']} r={adm[-1]['r']}% "
      f"price {adm[-1]['p']:.5f}; demand at Q_before = {demand(Q-adm[-1]['qMW']):.5f}, at Q_after={demand(Q)}")
nxt=offers[last+1]; print(f"first rejected {nxt['code']} r={nxt['r']} price {nxt['p']:.5f}; demand at Q={Q:.3f}: {demand(Q)}")
A={o['code'] for o in T['A']}; got={o['code'] for o in adm}
print("admitted==TabA:",got==A, "missing",A-got,"extra",got-A)
# merit-order check vs published numbering
pub=[('A',o['pos'],o['code']) for o in T['A']]+[('C',o['pos'],o['code']) for o in T['C']]
mine=[o['code'] for o in offers]
mm=[(i+1,pub[i],mine[i]) for i in range(len(mine)) if pub[i][2]!=mine[i]]
print("order mismatches:",len(mm)); 
byc={o['code']:o for o in offers}
for i,p,c in mm[:12]:
    a,b=byc[p[2]],byc[c]
    print(i,p,'mine',c,'| pub:',a['r'],a['crit'],a['dt'],'| mine:',b['r'],b['crit'],b['dt'])
# published monotonicity of rebates
pr=[byc[c]['r'] for _,_,c in pub]
print("published rebate non-increasing:",all(pr[i]>=pr[i+1] for i in range(len(pr)-1)))
# same-minute ties
cnt=collections.Counter(key(o) for o in offers); print("unresolved full ties (same minute):",sum(v for v in cnt.values() if v>1))
print("A min rebate",min(o['r'] for o in T['A']),"C max rebate",max(o['r'] for o in T['C']))
for t in 'BD':
    print(t,'rebate range',min(o['r'] for o in T[t]),max(o['r'] for o in T[t]))
