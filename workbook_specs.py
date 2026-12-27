from pathlib import Path
import pandas as pd,numpy as np,json
P=Path(__file__).resolve().parents[1]; D=P/'data'; V=P/'validation'
read=lambda s:pd.read_csv(D/(s+'.csv'))
def col(n):
 s=''
 while n:n,r=divmod(n-1,26);s=chr(65+r)+s
 return s
spec=[]
def add(name,headers,rows,raw=False):
 def clean(v):
  if pd.isna(v):return None
  if isinstance(v,np.generic):return v.item()
  return v
 spec.append(dict(name=name,headers=list(headers),rows=[[clean(v) for v in r] for r in rows],raw=raw))
def table(name,df):add(name,df.columns,df.itertuples(index=False,name=None),True)
p=read('economy_inputs');s=read('scenarios');b=read('opening_states');f=read('base_projections');fields=list(f.columns[2:])
loc={k:col(i+2) for i,k in enumerate(fields)}
active={}
rows=[]
for name,df,sel,prefix in [('Economy Inputs',p,6,'p'),('Scenario Inputs',s,7,'s'),('Opening States',b,6,'b')]:
 for i,k in enumerate(df.columns):
  c=col(i+2);active[prefix+k]=f"'Active Inputs'!$C${len(rows)+6}"
  rows.append([prefix+' / '+k,f"=INDEX('{name}'!${c}$6:${c}${len(df)+5},Dashboard!$C${sel})"])
Pp=lambda k:active['p'+k]
Ss=lambda k:active['s'+k]
Bb=lambda k:active['b'+k]
def FF(k,r):return f"'Forecast'!{loc[k]}{r}"
add('Dashboard',['Control / metric','Value','Meaning'],[
 ['Economy index',3,'1–16, see Economy Inputs'],['Scenario index',1,'1–43, see Scenario Inputs'],['Economy','='+Pp('economy'),'Synthetic economy'],['Scenario','='+Ss('scenario'),'Selected stress'],['Currency','='+Pp('currency'),'Fictional LCU'],['Year 5 debt / GDP','='+FF('debt_gdp',10),'Decimal'],['Year 20 debt / GDP','='+FF('debt_gdp',25),'Decimal'],['Year 5 GFN / GDP','='+FF('gfn_gdp',10),'Decimal'],['Year 5 fiscal deficit / GDP','='+FF('deficit_gdp',10),'Decimal'],['Year 5 reserves','='+FF('reserves',10),'RCU bn'],['Year 5 risk score','='+FF('risk_score',10),'0–100 vulnerability'],['Peak market gap',f"=MAX('Forecast'!{loc['funding_gap']}6:{loc['funding_gap']}25)",'LCU bn'],['Max reconciliation', '=MAX(Checks!E6:E25)','Absolute residual']])
add('Active Inputs',['Parameter','Selected value'],rows)
out=[]
for t in range(1,21):
 r=t+5
 q=lambda k:f'{loc[k]}{r}'
 prev=lambda k:Bb(k) if t==1 else f'{loc[k]}{r-1}'
 z=lambda k:f'({Ss(k)}*0.65^{t-1})'
 pp=Pp; ss=Ss
 cl=lambda a,l,h:f'MAX({l},MIN({h},{a}))'
 co=f'({z("commodity_shock")}*{pp("commodity_exposure")})'
 tax=ss('tax_adjust');sp=ss('spend_adjust')
 x={}
 x['year']=str(2026+t)
 x['real_growth']=cl(f'{pp("potential_growth")}+{z("growth_shock")}+0.30*{co}-{pp("fiscal_multiplier")}*({tax}+{sp})',-.2,.18)
 x['inflation']=cl(f'{pp("inflation_target")}+{z("inflation_shock")}',-.08,.35)
 x['nominal_growth']=f'(1+{q("real_growth")})*(1+{q("inflation")})-1'
 x['gdp']=f'{prev("gdp")}*(1+{q("nominal_growth")})';x['real_gdp']=f'{prev("real_gdp")}*(1+{q("real_growth")})'
 x['output_gap']=cl(f'0.65*{prev("output_gap")}+{q("real_growth")}-{pp("potential_growth")}',-.3,.2)
 x['unemployment']=cl(f'{pp("potential_unemployment")}-0.35*{q("output_gap")}',.015,.35)
 x['policy_rate']=cl(f'{pp("policy_rate")}+{z("rate_shock")}',0,.4)
 x['fx_depreciation']=cl(f'{pp("base_fx_dep")}+{z("fx_shock")}+0.30*({q("inflation")}-{pp("inflation_target")})',-.25,.6)
 x['fx']=f'{prev("fx")}*(1+{q("fx_depreciation")})'
 x['revenue']=f'{q("gdp")}*'+cl(f'{pp("revenue_ratio")}+{pp("tax_gap_sensitivity")}*{q("output_gap")}+{z("revenue_shock")}+0.22*{co}+{tax}',.03,.7)
 for k,w in [('direct_tax',.44),('indirect_tax',.42),('non_tax',.14)]:x[k]=f'{q("revenue")}*{w}'
 x['primary_spend']=f'{q("gdp")}*'+cl(f'{pp("primary_spend_ratio")}-0.10*{q("output_gap")}+{z("spend_shock")}-{sp}',.04,.8)
 for k,w in [('subsidies',.11),('social',.25),('infrastructure',.13),('defence',.09),('health',.14),('education',.13),('other_spend',.15)]:x[k]=f'{q("primary_spend")}*{w}'
 x['primary_balance']=f'{q("revenue")}-{q("primary_spend")}';x['primary_balance_gdp']=f'{q("primary_balance")}/{q("gdp")}'
 x['cyclically_adjusted_pb']=f'{q("primary_balance_gdp")}-({pp("tax_gap_sensitivity")}+0.10)*{q("output_gap")}'
 x['open_dom']=prev('dom_debt');x['open_fx']=prev('fx_debt');x['fx_revaluation']=f'{q("open_fx")}*{q("fx_depreciation")}'
 fxadj=f'({q("open_fx")}+{q("fx_revaluation")})'
 x['market_dom_rate']=cl(f'{pp("dom_coupon")}+{z("rate_shock")}+0.35*{z("inflation_shock")}+0.25*{z("slope_shock")}',0,.4)
 x['market_fx_rate']=cl(f'{pp("fx_coupon")}+0.60*{z("rate_shock")}+0.10*{z("slope_shock")}',0,.3)
 for pref in ['dom','fx']:
  x[pref+'_cost']=f'{prev(pref+"_cost")}+({pp(pref+"_float")}+(1-{pp(pref+"_float")})/{pp(pref+"_tenor")})*({q("market_"+pref+"_rate")}-{prev(pref+"_cost")})'
 x['interest']=f'{q("open_dom")}*{q("dom_cost")}+{fxadj}*{q("fx_cost")}'
 x['overall_deficit']=f'{q("interest")}-{q("primary_balance")}';x['deficit_gdp']=f'{q("overall_deficit")}/{q("gdp")}'
 x['crystallised']=f'{prev("gdp")}*{pp("contingent_ratio")}*{ss("crystal_fraction")}' if t==1 else '0'
 x['other_sfa']=f'{q("gdp")}*{pp("other_sfa_ratio")}';x['cash_sfa']=f'{q("crystallised")}+{q("other_sfa")}'
 x['dom_maturity']=f'{q("open_dom")}/{pp("dom_tenor")}';x['fx_maturity']=f'{fxadj}/{pp("fx_tenor")}';x['maturity']=f'{q("dom_maturity")}+{q("fx_maturity")}'
 need=f'({q("maturity")}+{q("overall_deficit")}+{q("cash_sfa")})'
 x['gfn']=f'MAX(0,{need})';x['gfn_gdp']=f'{q("gfn")}/{q("gdp")}'
 x['surplus_cash']=f'MAX(0,-{need})';x['market_funding']=f'{q("gfn")}*'+cl(f'{pp("market_capacity")}-{z("market_loss")}',0,1)
 x['funding_gap']=f'{q("gfn")}-{q("market_funding")}';x['new_fx']=f'{q("market_funding")}*{pp("new_fx_share")}';x['new_dom']=f'{q("market_funding")}-{q("new_fx")}'
 x['dom_debt']=f'{q("open_dom")}-{q("dom_maturity")}+{q("new_dom")}+{q("funding_gap")}';x['fx_debt']=f'{fxadj}-{q("fx_maturity")}+{q("new_fx")}'
 x['gross_debt']=f'{q("dom_debt")}+{q("fx_debt")}';x['liquid']=f'{prev("liquid")}+{q("surplus_cash")}';x['net_debt']=f'{q("gross_debt")}-{q("liquid")}'
 for k,a0 in [('debt_gdp','gross_debt'),('net_debt_gdp','net_debt')]:x[k]=f'{q(a0)}/{q("gdp")}'
 x['interest_revenue']=f'{q("interest")}/{q("revenue")}'
 x['interest_growth_diff']=f'{q("interest")}/({q("open_dom")}+{fxadj})-{q("nominal_growth")}'
 x['stabilising_pb_gdp']=f'({q("interest")}+{q("fx_revaluation")}+{q("cash_sfa")}-({q("open_dom")}+{q("open_fx")})*{q("nominal_growth")})/{q("gdp")}'
 x['primary_adjustment_gap']=f'{q("stabilising_pb_gdp")}-{q("primary_balance_gdp")}'
 x['ca']=f'{q("gdp")}*({pp("ca_ratio")}+0.60*{co}+0.10*{q("fx_depreciation")}-0.15*({q("real_growth")}-{pp("potential_growth")}))'
 x['ca_gdp']=f'{q("ca")}/{q("gdp")}';x['imports']=f'{q("gdp")}*{pp("import_ratio")}*(1+0.15*{q("fx_depreciation")})'
 x['private_capital_rcu']=f'{q("gdp")}*({pp("private_capital_ratio")}+{z("capital_flow_shock")})/{q("fx")}'
 x['gov_financial_flow_rcu']=f'({q("new_fx")}-{q("fx_maturity")})/{q("fx")}'
 x['reserve_open']=prev('reserves'); ru=f'({q("reserve_open")}+{q("ca")}/{q("fx")}+{q("private_capital_rcu")}+{q("gov_financial_flow_rcu")})'
 x['external_gap_rcu']=f'MAX(0,-{ru})';x['reserves']=f'MAX(0,{ru})'
 priv=f'({q("gdp")}*{pp("private_ext_ratio")}/{q("fx")})'
 x['external_debt_rcu']=f'{q("fx_debt")}/{q("fx")}+{priv}';x['short_external_rcu']=f'{q("fx_debt")}/{pp("fx_tenor")}/{q("fx")}+{priv}*{pp("private_st_share")}'
 x['reserve_to_short_debt']=f'IFERROR({q("reserves")}/{q("short_external_rcu")},0)';x['import_months']=f'12*{q("reserves")}/({q("imports")}/{q("fx")})'
 x['debt_score']=cl(f'({q("debt_gdp")}-0.3)/1.2',0,1);x['afford_score']=cl(f'{q("interest_revenue")}/0.35',0,1);x['refi_score']=cl(f'{q("gfn_gdp")}/0.30',0,1)
 x['liquidity_score']=cl(f'1-{q("reserve_to_short_debt")}/1.5',0,1)
 x['macro_score']=cl(f'(ABS({q("inflation")}-{pp("inflation_target")})+ABS({q("real_growth")}-{pp("potential_growth")}))/0.12',0,1);x['contingent_score']=cl(f'{pp("contingent_ratio")}/0.3',0,1)
 x['risk_score']='100*('+ '+'.join(f'{w}*{q(k)}' for k,w in [('debt_score',.25),('afford_score',.2),('refi_score',.2),('liquidity_score',.15),('macro_score',.1),('contingent_score',.1)])+')'
 x['stock_flow_residual']=f'{q("gross_debt")}-({q("open_dom")}+{fxadj}+{q("overall_deficit")}+{q("cash_sfa")}+{q("surplus_cash")})'
 x['financing_residual']=f'{q("gfn")}-{q("market_funding")}-{q("funding_gap")}'
 x['bop_residual']=f'{q("reserves")}-({ru}+{q("external_gap_rcu")})'
 assert set(x)==set(fields),(set(fields)-set(x),set(x)-set(fields))
 out.append([2026+t if k=='year' else '='+x[k] for k in fields])
add('Forecast',fields,out)
views={
'Macro Path':'gdp real_gdp real_growth inflation nominal_growth output_gap unemployment policy_rate fx fx_depreciation',
'Budget Revenue':'revenue direct_tax indirect_tax non_tax',
'Budget Spend':'primary_spend subsidies social infrastructure defence health education other_spend',
'Fiscal Balance':'revenue primary_spend primary_balance primary_balance_gdp interest overall_deficit deficit_gdp cyclically_adjusted_pb',
'Debt Stock':'open_dom open_fx fx_revaluation dom_debt fx_debt gross_debt liquid net_debt',
'Interest Costs':'dom_cost fx_cost market_dom_rate market_fx_rate interest interest_revenue interest_growth_diff',
'Maturity':'dom_maturity fx_maturity maturity new_dom new_fx',
'Financing':'maturity overall_deficit cash_sfa gfn gfn_gdp market_funding funding_gap surplus_cash',
'SFA':'fx_revaluation crystallised other_sfa cash_sfa stock_flow_residual',
'Debt Stabilisation':'debt_gdp nominal_growth interest_growth_diff stabilising_pb_gdp primary_balance_gdp primary_adjustment_gap',
'External Sector':'ca ca_gdp imports external_debt_rcu short_external_rcu reserve_to_short_debt import_months',
'Reserve Bridge':'reserve_open ca fx private_capital_rcu gov_financial_flow_rcu reserves external_gap_rcu bop_residual',
'Risk Score':'debt_score afford_score refi_score liquidity_score macro_score contingent_score risk_score',
'Contingent Calls':'crystallised other_sfa cash_sfa gross_debt',
'Fiscal Policy':'output_gap primary_balance_gdp cyclically_adjusted_pb stabilising_pb_gdp primary_adjustment_gap',
'Debt Metrics':'gross_debt net_debt debt_gdp net_debt_gdp gfn_gdp interest_revenue',
'Debt FX':'open_fx fx_revaluation fx_maturity new_fx fx_debt fx fx_depreciation'}
for nm,v in views.items():
 ks=['year']+v.split();add(nm,ks,[['='+FF(k,r) for k in ks] for r in range(6,26)])
for nm,df in [('Economy Inputs',p),('Scenario Inputs',s),('Opening States',b),('History',read('historical_macro')),('Bond Universe',read('bond_universe')),('Portfolio Metrics',read('bond_portfolio')),('Bond Maturities',read('bond_maturities')),('Curve Parameters',read('curve_parameters')),('Yield Curves',read('yield_curves')),('Bond Repricing',read('bond_repricing')),('Contingent Exposures',read('contingent_exposures')),('Base Projections',f),('Stress Summary',read('stress_summary'))]:table(nm,df)
st=read('stress_annual')
table('Stress Severe',st[st.scenario_id=='S41'])
table('Consolidation',read('stress_summary').query("scenario_id in ['S32','S33','S34','S35']"))
for nm,fn in [('Debt Optim Grid','debt_optimization_grid'),('Fiscal Optim Grid','fiscal_optimization_grid'),('Optim Best','optimization_best'),('MC Summary','mc_summary'),('MC Fan','mc_fan'),('MC Correlation','mc_correlation')]:table(nm,read(fn))
table('MC Sample',read('mc_paths').head(150))
add('Score Rules',['Indicator','Weight','Normalisation'],[['Debt/GDP',.25,'clip((debt/GDP-0.3)/1.2,0,1)'],['Interest/revenue',.2,'clip(interest/revenue/0.35,0,1)'],['GFN/GDP',.2,'clip(GFN/GDP/0.30,0,1)'],['Reserves',.15,'clip(1-reserves/short debt/1.5,0,1)'],['Macro',.1,'clip((inflation gap + growth gap)/0.12,0,1)'],['Contingent',.1,'clip(exposure/GDP/0.30,0,1)']])
add('Checks',['Year','Stock flow','Financing','Max abs','BOP','Status'],[['='+FF('year',r),'='+FF('stock_flow_residual',r),'='+FF('financing_residual',r),f'=MAX(ABS(C{r}),ABS(D{r}),ABS(F{r}))','='+FF('bop_residual',r),f'=IF(E{r}<=0.000001,"PASS","FAIL")'] for r in range(6,26)])
add('Curve Model',['Tenor','Beta0','Beta1','Beta2','Tau','Credit spread','Base yield','Scenario yield'],[[t]+[f"=INDEX('Curve Parameters'!{col(j)}$6:{col(j)}$37,2*Dashboard!$C$6-1)" for j in range(4,9)]+[f'=C{r}+D{r}*(1-EXP(-B{r}/F{r}))/(B{r}/F{r})+E{r}*((1-EXP(-B{r}/F{r}))/(B{r}/F{r})-EXP(-B{r}/F{r}))+G{r}',f'=H{r}+{Ss("rate_shock")}+{Ss("slope_shock")}*(B{r}/20-0.5)'] for r,t in enumerate([.25,.5,1,2,3,5,7,10,15,20,30],6)])
add('Start Here',['Section','Instructions'],[['Scope','Synthetic research. No actual sovereign data or ratings.'],['Controls','Edit Dashboard C6/C7 using integer indices; 3/1 is Caldran base.'],['Live','Green formulas: Forecast, active inputs, linked schedules, curve and checks.'],['Snapshots','Blue data: Python output or input. Scenario changes do not rerun snapshots.'],['Units','LCU bn per economy; RCU bn reserves and external exposures. Ratios are decimal.'],['Validation','Full case file under validation; workbook is a stratified sample.'],['Funding gap','Model assumes a hypothetical domestic backstop/arrears, not guaranteed funding.'],['History','2012–2026; projections 2027–2046.'],['Monte Carlo','30,000 paths for Caldran; seed 58058; see scripts and methodology.']])
assert 40<=len(spec)<=50,len(spec)
(P/'code/workbook_spec.json').write_text(json.dumps(spec,allow_nan=False))
v=pd.read_csv(V/'validation_cases.csv');sample=v.groupby('group',group_keys=False).apply(lambda a:a.sample(min(len(a),max(30,int(2300*len(a)/len(v)))),random_state=58),include_groups=False) if False else pd.concat([a.sample(min(len(a),max(30,int(2300*len(a)/len(v)))),random_state=58) for _,a in v.groupby('group')])
(P/'code/validation_spec.json').write_text(json.dumps(sample.iloc[:,:6].values.tolist()))
print('Sheets',len(spec),'Validation sample',len(sample))
