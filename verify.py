import engine as e
import numpy as np,pandas as pd
gold=e.read('stress_annual');summ=e.TABLES['stress_summary'];out=[]
def compare(a,b,group,case,tol=1e-6):
 a=np.asarray(a,float);b=np.asarray(b,float);d=np.abs(a-b);ok=(np.isnan(a)&np.isnan(b))|(np.isfinite(a)&np.isfinite(b)&(d<=tol+np.abs(b)*5.1e-12));out.append(dict(group=group,case=case,values=int(a.size),passed=int(ok.sum()),failed=int(a.size-ok.sum()),max_abs_error=float(np.nanmax(d)) if np.isfinite(d).any() else 0))
for p in e.P.to_dict('records'):
 pid=p['economy_id'];b=e.pick(e.B,'economy_id',pid)
 for s in e.S.to_dict('records'):
  sid=s['scenario_id'];case=pid+'/'+sid;rows=pd.DataFrame(e.M.run(p,b,s));g=gold[(gold.economy_id==pid)&(gold.scenario_id==sid)].sort_values('year');compare(rows.to_numpy(),g[rows.columns].to_numpy(),'Forecast fields',case)
  x=e.summarise(rows);r=summ[(summ.economy_id==pid)&(summ.scenario_id==sid)].iloc[0];compare(list(x.values()),[r[k] for k in x],'Stress metrics',case)
  for k in ['stock_flow_residual','financing_residual','bop_residual']:compare(rows[k],np.zeros(20),k,case)
for a in e.TABLES['bond_universe'].to_dict('records'):
 v=e.M.price(a['face_bn'],a['coupon'],a['tenor'],a['yield_rate'],a['instrument'],a['expected_inflation'],a['reference_rate'],a['float_spread']);compare([v],[a['price_bn']],'Bond prices',a['bond_id'],1e-7)
pairs={'Parallel +100bp':(.01,0),'Parallel -100bp':(-.01,0),'Steepening':(0,.02),'Flattening':(0,-.02),'Inversion':(.03,-.06)}
for pid in e.P.economy_id:
 for lbl,(par,sl) in pairs.items():
  d=e.pricing({'economy_id':pid,'parallel':par,'slope':sl}); ref=e.TABLES['bond_repricing'];ref=ref[(ref.economy_id==pid)&(ref.scenario==lbl)].set_index('bond_id')
  for r in d['bonds']:
   compare([r['stressed_price_bn'],r['stressed_yield'],r['change_lcu']],[ref.loc[r['bond_id'],'stressed_price_bn'],ref.loc[r['bond_id'],'stressed_yield'],ref.loc[r['bond_id'],'price_change_lcu']],'Bond shock repricing',r['bond_id']+'/'+lbl)
df=pd.DataFrame(out);df.to_csv(e.ROOT/'application_validation.csv',index=False);print(df.groupby('group')[['values','passed','failed']].sum());print('TOTAL',df['values'].sum(),df['failed'].sum());assert df.failed.sum()==0
