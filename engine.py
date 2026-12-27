"""Read-only integration of supplied SOVRANA model and canonical inputs."""
import sys,json,math
from pathlib import Path
from itertools import product
import numpy as np,pandas as pd
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'finance/code'))
import model as M
DATA=ROOT/'finance/data'
def read(k):return pd.read_csv(DATA/(k+'.csv'))
P=read('economy_inputs');B=read('opening_states');S=read('scenarios')
TABLES={k:read(k) for k in ['historical_macro','base_projections','bond_maturities','bond_portfolio','bond_repricing','bond_universe','contingent_exposures','curve_parameters','debt_optimization_grid','fiscal_optimization_grid','mc_correlation','mc_fan','mc_summary','optimization_best','stress_summary','yield_curves']}
def clean(v):
 if isinstance(v,pd.DataFrame):return clean(v.to_dict('records'))
 if isinstance(v,np.ndarray):return clean(v.tolist())
 if isinstance(v,np.generic):return clean(v.item())
 if isinstance(v,dict):return {k:clean(x) for k,x in v.items()}
 if isinstance(v,(list,tuple)):return [clean(x) for x in v]
 if isinstance(v,float) and not math.isfinite(v):return None
 return v
def pick(t,key,v):
 r=t[t[key]==v]
 if r.empty:raise ValueError('Unknown '+key)
 return r.iloc[0].to_dict()
def bounded(x,k,lo,hi,integer=False):
 if isinstance(x,bool):raise ValueError(k+' must be numeric')
 x=float(x)
 if not np.isfinite(x) or not lo<=x<=hi or (integer and x!=int(x)):raise ValueError(f'{k} must be between {lo} and {hi}'+(' (integer)' if integer else ''))
 return int(x) if integer else x
PR={'potential_growth':(-.1,.18),'inflation_target':(-.08,.35),'revenue_ratio':(.03,.7),'primary_spend_ratio':(.04,.8),'new_fx_share':(0,1),'dom_float':(0,1),'fx_float':(0,1),'market_capacity':(0,1),'dom_tenor':(1,30),'fx_tenor':(1,30),'dom_coupon':(0,.4),'fx_coupon':(0,.3)}
SR={k:(-.3,.3) for k in M.keys};SR.update(market_loss=(0,1),crystal_fraction=(0,1),fx_shock=(-.25,.6),commodity_shock=(-1,1),tax_adjust=(-.1,.1),spend_adjust=(-.1,.1))
def params(q):
 pid=q.get('economy_id','SOV03');p=pick(P,'economy_id',pid);b=pick(B,'economy_id',pid);s=pick(S,'scenario_id',q.get('scenario_id','S00'))
 for k,v in q.get('economy_overrides',{}).items():
  if k not in PR:raise ValueError('Unknown economy input '+k)
  p[k]=bounded(v,k,*PR[k])
 for k,v in q.get('overrides',{}).items():
  if k not in SR:raise ValueError('Unknown scenario driver '+k)
  s[k]=bounded(v,k,*SR[k])
 M.validate(p,s);return p,b,s
def summarise(r):
 first=r.iloc[0];fifth=r.iloc[4];last=r.iloc[-1]
 return dict(debt_gdp_y1=first.debt_gdp,debt_gdp_y5=fifth.debt_gdp,debt_gdp_y20=last.debt_gdp,deficit_gdp_y5=fifth.deficit_gdp,peak_gfn_gdp=r.gfn_gdp.max(),peak_debt_gdp=r.debt_gdp.max(),min_import_months=r.import_months.min(),total_funding_gap=r.funding_gap.sum(),total_external_gap_rcu=r.external_gap_rcu.sum(),interest_y5=fifth.interest,debt_service_y5=fifth.interest+fifth.maturity,risk_score_y5=fifth.risk_score,reserve_y5=fifth.reserves,stabilising_pb_y5=fifth.stabilising_pb_gdp)
def calculate(q):
 p,b,s=params(q);r=pd.DataFrame(M.run(p,b,s));r.insert(0,'scenario_id',s['scenario_id']);r.insert(0,'economy_id',p['economy_id'])
 return dict(economy=p,opening=b,scenario=s,annual=r,summary=summarise(r))
def simulate(q):
 p,b,s=params(q);n=bounded(q.get('paths',30000),'paths',1000,30000,True);seed=bounded(q.get('seed',58058),'seed',0,2**32-1,True)
 loads=np.array([-.55,.5,.65,.60,-.45,-.6,-.55]);corr=np.outer(loads,loads)+np.diag(1-loads**2);L=np.linalg.cholesky(corr)
 z=np.random.default_rng(seed).standard_normal((n,7))@L.T;x=z*np.array([.025,.025,.018,.15,.25,.018,.035])
 shock={**s,**{k:s[k]+v for k,v in zip(['growth_shock','inflation_shock','rate_shock','fx_shock','commodity_shock','revenue_shock','capital_flow_shock'],x.T)}}
 shock.update(market_loss=np.clip(s['market_loss']+np.clip(.12+.10*z[:,2]+.08*z[:,3],0,.85),0,1),crystal_fraction=np.clip(s['crystal_fraction']+np.clip(.05+.06*z[:,2],0,.5),0,1))
 rows=M.run(p,b,shock);fields=['debt_gdp','deficit_gdp','gfn_gdp','reserves','import_months','funding_gap','external_gap_rcu','primary_adjustment_gap']; fan=[];m={}
 for k in fields:
  xx=np.stack([np.broadcast_to(o[k],(n,)) for o in rows],axis=1)
  for t in range(20):
   qs=np.quantile(xx[:,t],[.01,.05,.25,.5,.75,.95,.99]);fan.append(dict(economy_id=p['economy_id'],year=2027+t,metric=k,**dict(zip(['p01','p05','p25','p50','p75','p95','p99'],qs)),mean=xx[:,t].mean()))
  m[k+'_y5']=xx[:,4];m[k+'_min']=xx.min(axis=1)
  if k=='debt_gdp':m['stable_y20']=(xx[:,-1]<=xx[:,-2])
  if k in ['funding_gap','external_gap_rcu']:m[k+'_total']=xx.sum(axis=1)
 y=m['debt_gdp_y5'];v=np.quantile(y,.95)
 stats=dict(economy_id=p['economy_id'],paths=n,seed=seed,prob_funding_gap=(m['funding_gap_total']>1e-8).mean(),prob_external_gap=(m['external_gap_rcu_total']>1e-8).mean(),prob_reserve_depletion=(m['reserves_min']<1e-8).mean(),prob_stable_y20=m['stable_y20'].mean(),prob_debt_above_100_y5=(y>1).mean(),debt_gdp_y5_p95=v,debt_gdp_y5_es95=y[y>=v].mean(),debt_gdp_y5_median=np.median(y))
 return dict(scenario_id=s['scenario_id'],stats=stats,fan=fan)
def optimise(q):
 p,b,s=params(q);od=[];fp=[]
 # Candidate objective and constraints match original methodology; selected stress overlay adds to current scenario.
 for tenor,foreign,floating in product([4,6,8,10,12],[0,.15,.30,.45],[.05,.20,.35]):
  pp=p|dict(dom_tenor=tenor,fx_tenor=tenor+1,new_fx_share=foreign,dom_float=floating,fx_float=floating,dom_coupon=max(0,p['dom_coupon']+.001*(tenor-p['dom_tenor'])-.004*(floating-p['dom_float'])),fx_coupon=max(0,p['fx_coupon']+.001*(tenor-p['fx_tenor'])))
  r=pd.DataFrame(M.run(pp,b,s,5));stress=pd.DataFrame(M.run(pp,b,s|dict(rate_shock=s['rate_shock']+.025,fx_shock=s['fx_shock']+.20,market_loss=min(1,s['market_loss']+.15)),5))
  peak=r.gfn_gdp.max();fxshare=r.iloc[-1].fx_debt/r.iloc[-1].gross_debt;cost=r.interest.sum()/r.gdp.sum();gap=stress.funding_gap.sum()/stress.gdp.sum()
  od.append(dict(tenor=tenor,new_fx_share=foreign,floating_share=floating,mean_interest_gdp=cost,peak_gfn_gdp=peak,terminal_fx_share=fxshare,stress_gap_gdp=gap,objective=cost+.10*peak,feasible=int(peak<=.25 and fxshare<=.45 and gap<=.06)))
 for tax,sp in product(np.arange(0,.051,.01),np.arange(0,.051,.01)):
  r=pd.DataFrame(M.run(p,b,s|dict(tax_adjust=s['tax_adjust']+tax,spend_adjust=s['spend_adjust']+sp),5));last=r.iloc[-1];stable=int(last.debt_gdp<=r.iloc[-2].debt_gdp+1e-8 and last.debt_gdp<=(b['dom_debt']+b['fx_debt'])/b['gdp'])
  fp.append(dict(tax_adjust=tax,spend_adjust=sp,total_adjust=tax+sp,terminal_debt_gdp=last.debt_gdp,terminal_growth=last.real_growth,stable=stable,feasible=int(stable and last.real_growth>=.005 and tax+sp<=.08),objective=tax+sp+.1*sp))
 best=lambda a:min([x for x in a if x['feasible']],key=lambda x:x['objective'],default=None)
 return dict(economy_id=p['economy_id'],scenario_id=s['scenario_id'],debt=od,fiscal=fp,best_debt=best(od),best_fiscal=best(fp))
def pricing(q):
 p,b,s=params(q);cp=TABLES['curve_parameters'];bonds=TABLES['bond_universe'];rows=[];curve=[]
 parallel=bounded(q.get('parallel',0),'parallel',-.1,.2);slope=bounded(q.get('slope',0),'slope',-.1,.2)
 for c in cp[cp.economy_id==p['economy_id']].to_dict('records'):
  for t in [.25,.5,1,2,3,5,7,10,15,20,30]:
   y=float(M.ns(t,c['beta0'],c['beta1'],c['beta2'],c['tau']))+c['credit_spread']
   curve.append(dict(denomination=c['denomination'],tenor=t,base_yield=y,stressed_yield=y+parallel+slope*(t/20-.5)))
 for a in bonds[bonds.economy_id==p['economy_id']].to_dict('records'):
  y=max(-.005,a['yield_rate']+parallel+slope*(a['tenor']/20-.5));newref=max(0,a['reference_rate']+parallel-.5*slope);px=M.price(a['face_bn'],a['coupon'],a['tenor'],y,a['instrument'],a['expected_inflation'],newref,a['float_spread'])
  fx=a['face_lcu']/a['face_bn'];rows.append(dict(**a,stressed_yield=y,stressed_price_bn=px,stressed_price_lcu=px*fx,change_lcu=px*fx-a['price_lcu']))
 return dict(curve=curve,bonds=rows,parallel=parallel,slope=slope)
def initial():
 v=pd.read_csv(ROOT/'finance/validation/validation_cases.csv');group=v.groupby('group').agg(cases=('case_id','size'),passed=('status',lambda s:(s=='PASS').sum())).reset_index()
 replay=pd.read_csv(ROOT/'application_validation.csv') if (ROOT/'application_validation.csv').exists() else pd.DataFrame()
 return dict(economies=P,scenarios=S,opening=B,**TABLES,initial=calculate({}),pricing=pricing({}),reference_validation=group,replay=replay)
