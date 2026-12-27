"""SOVRANA: synthetic sovereign stock-flow and portfolio model. All rates decimals."""
from pathlib import Path
import numpy as np, pandas as pd
from itertools import product
P=Path(__file__).resolve().parents[1]; D=P/'data'; V=P/'validation'; D.mkdir(exist_ok=True); V.mkdir(exist_ok=True)
SEED=58001; MC_SEED=58058; NPATH=30000
def write(x,name,folder=D):
    pd.DataFrame(x).to_csv(folder/(name+'.csv'),index=False,float_format='%.12g')
def clip(x,a,b): return np.clip(x,a,b)
# All fictional economies, each with distinct fictional local currency. Flow ratios end-year nominal GDP.
profiles=[
('Aurelian','Advanced',.020,.020,.34,.34,.58,.08,.025,.26,.04,.02,.018),
('Borevian','Advanced',.016,.019,.39,.40,.75,.06,.021,.28,.035,.01,.025),
('Caldran','Emerging',.042,.045,.23,.25,.62,.28,.065,.24,.07,-.015,.035),
('Demeris','Developing',.052,.060,.17,.205,.48,.45,.075,.32,.08,-.035,.040),
('Eldovar','Commodity exporter',.037,.036,.28,.27,.45,.29,.052,.31,.15,.035,.030),
('Faronic','Highly indebted',.018,.042,.29,.33,1.18,.34,.080,.19,.08,-.025,.045),
('Galenor','Export-oriented',.035,.025,.26,.255,.49,.15,.036,.42,.04,.045,.020),
('Hesperon','Infrastructure-intensive',.049,.043,.22,.27,.64,.30,.064,.29,.07,-.030,.045),
('Istravia','Advanced',.015,.017,.41,.405,.90,.05,.022,.25,.03,.018,.025),
('Jorvane','Emerging',.040,.055,.21,.245,.67,.32,.070,.27,.06,-.020,.040),
('Kestovar','Developing',.046,.072,.16,.21,.55,.52,.090,.33,.10,-.040,.045),
('Lumerys','Commodity exporter',.031,.038,.30,.295,.51,.36,.055,.30,.20,.025,.035),
('Marevia','Highly indebted',.021,.050,.25,.30,1.30,.43,.092,.21,.06,-.030,.050),
('Noverin','Export-oriented',.043,.026,.27,.265,.41,.18,.038,.47,.05,.040,.025),
('Orvessa','Infrastructure-intensive',.045,.048,.24,.29,.71,.35,.068,.30,.08,-.025,.050),
('Praxilon','Emerging',.036,.041,.25,.26,.60,.22,.058,.28,.06,-.010,.030)]
pars=[]
for i,(name,typ,g,pi,rev,sp,d,fxs,rate,imp,commodity,ca,liquid) in enumerate(profiles):
    pars.append(dict(economy_id=f'SOV{i+1:02}',economy=name,profile=typ,currency=f'X{i+1:02}',reserve_currency='RCU',potential_growth=g,inflation_target=pi,revenue_ratio=rev,primary_spend_ratio=sp,initial_debt_ratio=d,target_fx_share=fxs,policy_rate=rate,import_ratio=imp,commodity_exposure=commodity,ca_ratio=ca,liquid_asset_ratio=liquid,initial_gdp=500+170*i,initial_fx=0.8+0.45*i,initial_reserve_ratio=.12+(.025*(i%5)),potential_unemployment=.045+.008*(i%6),tax_gap_sensitivity=.35,fiscal_multiplier=.65+.07*(i%4),base_fx_dep=max(.002,pi-.02),dom_tenor=6+i%4,fx_tenor=7+i%4,dom_coupon=rate+.015,fx_coupon=.025+.40*rate,dom_float=.15+.025*(i%4),fx_float=.12+.02*(i%3),new_fx_share=fxs,market_capacity=1.,private_ext_ratio=.18+.025*(i%5),private_st_share=.25,private_capital_ratio=.015,other_sfa_ratio=.002))
economies=pd.DataFrame(pars)
# six contingent categories, exposures as % of opening-year GDP; not recognised debt until crystallised
cl_names=['Government guarantees','PPP guarantees','SOE support','Infrastructure commitments','Bank recapitalisation','Pension obligations']
cl_shares=np.array([.025,.018,.035,.022,.035,.055]); clrows=[]
for p in pars:
    fac=1.3 if p['profile'] in ['Highly indebted','Infrastructure-intensive'] else .85 if p['profile']=='Advanced' else 1.
    for cat,ratio in zip(cl_names,cl_shares*fac):
        clrows.append(dict(economy_id=p['economy_id'],category=cat,exposure_gdp=ratio,recognised_debt=0,crystallisation_base=0))
    p['contingent_ratio']=float(sum(cl_shares*fac))
contingent=pd.DataFrame(clrows)
# shocks are peak absolute changes/relative fractions, mean revert except structural fiscal policy.
keys=['growth_shock','inflation_shock','rate_shock','fx_shock','commodity_shock','revenue_shock','spend_shock','capital_flow_shock','market_loss','crystal_fraction','tax_adjust','spend_adjust','slope_shock']
zero=dict.fromkeys(keys,0.)
def S(name,**kw):return dict(scenario=name,**(zero|kw))
sdefs=[S('Base'),S('Mild recession',growth_shock=-.02),S('Deep recession',growth_shock=-.05),S('Prolonged stagnation',growth_shock=-.035,capital_flow_shock=-.01),S('Inflation +200bp',inflation_shock=.02),S('Inflation +500bp',inflation_shock=.05),S('Deflation',inflation_shock=-.035,growth_shock=-.01),S('Rates +100bp',rate_shock=.01),S('Rates +300bp',rate_shock=.03),S('Rates -100bp',rate_shock=-.01),S('FX depreciation 10%',fx_shock=.10),S('FX depreciation 25%',fx_shock=.25),S('FX appreciation',fx_shock=-.10),S('Commodity collapse 20%',commodity_shock=-.20),S('Commodity collapse 40%',commodity_shock=-.40),S('Commodity boom',commodity_shock=.30),S('Tax contraction 2pp',revenue_shock=-.02),S('Tax contraction 5pp',revenue_shock=-.05),S('Subsidy escalation',spend_shock=.025),S('Infrastructure overrun',spend_shock=.035,crystal_fraction=.10),S('Bank recapitalisation',crystal_fraction=.25),S('SOE support',crystal_fraction=.15),S('PPP guarantee call',crystal_fraction=.10),S('Pension support',crystal_fraction=.20),S('Capital outflow 3pp',capital_flow_shock=-.03),S('Capital outflow 8pp',capital_flow_shock=-.08),S('Market closure 30%',market_loss=.30),S('Market closure 70%',market_loss=.70),S('Total refinancing failure',market_loss=1.),S('Yield steepening',slope_shock=.02),S('Yield flattening',slope_shock=-.02),S('Yield inversion',rate_shock=.03,slope_shock=-.05),S('Tax consolidation',tax_adjust=.02),S('Spending consolidation',spend_adjust=.02),S('Balanced consolidation',tax_adjust=.01,spend_adjust=.01),S('Growth stimulus',spend_adjust=-.02),S('Fiscal slippage',tax_adjust=-.015,spend_adjust=-.015),S('Stagflation',growth_shock=-.03,inflation_shock=.045,rate_shock=.02),S('FX and funding crisis',fx_shock=.30,market_loss=.55,capital_flow_shock=-.05),S('Commodity and fiscal crisis',commodity_shock=-.45,revenue_shock=-.03,spend_shock=.02),S('Bank and funding crisis',crystal_fraction=.35,market_loss=.40,rate_shock=.025),S('Combined severe',growth_shock=-.06,inflation_shock=.06,rate_shock=.045,fx_shock=.35,commodity_shock=-.45,revenue_shock=-.04,spend_shock=.04,capital_flow_shock=-.07,market_loss=.65,crystal_fraction=.4),S('Benign recovery',growth_shock=.02,inflation_shock=-.005,rate_shock=-.01,capital_flow_shock=.02)]
scenarios=pd.DataFrame([dict(scenario_id=f'S{i:02}',**s) for i,s in enumerate(sdefs)])
def validate(p,s):
    if any(p[k]<=0 for k in ['dom_tenor','fx_tenor','initial_gdp','initial_fx']):raise ValueError('nonpositive denominator')
    for k in ['new_fx_share','target_fx_share','dom_float','fx_float','market_capacity']:
        if not 0<=p[k]<=1:raise ValueError('share outside [0,1]')
    if np.any(np.asarray(s.get('market_loss',0))<0) or np.any(np.asarray(s.get('market_loss',0))>1):raise ValueError('market loss outside [0,1]')
    if np.any(np.asarray(s.get('crystal_fraction',0))<0) or np.any(np.asarray(s.get('crystal_fraction',0))>1):raise ValueError('crystallisation outside [0,1]')
def start(p):
    g=p['initial_gdp']; d=g*p['initial_debt_ratio']
    return dict(gdp=g,real_gdp=g,dom_debt=d*(1-p['target_fx_share']),fx_debt=d*p['target_fx_share'],fx=p['initial_fx'],reserves=g*p['initial_reserve_ratio']/p['initial_fx'],liquid=g*p['liquid_asset_ratio'],dom_cost=p['dom_coupon'],fx_cost=p['fx_coupon'],output_gap=0,unemployment=p['potential_unemployment'])
def step(p,b,s,t,year,history=False):
    """One annual step. Arrays allowed for stochastic shock drivers. t starts at 1."""
    a=1. if history else .65**(t-1)
    z=lambda k:s.get(k,0)*a
    taxadj=s.get('tax_adjust',0);spadj=s.get('spend_adjust',0)
    commodity=z('commodity_shock')*p['commodity_exposure']
    growth=clip(p['potential_growth']+z('growth_shock')+.30*commodity-p['fiscal_multiplier']*(taxadj+spadj),-.20,.18)
    infl=clip(p['inflation_target']+z('inflation_shock'),-.08,.35)
    nom=(1+growth)*(1+infl)-1
    g=b['gdp']*(1+nom); real=b['real_gdp']*(1+growth)
    gap=clip(.65*b['output_gap']+growth-p['potential_growth'],-.30,.20)
    unemployment=clip(p['potential_unemployment']-.35*gap,.015,.35)
    fxdep=clip(p['base_fx_dep']+z('fx_shock')+.30*(infl-p['inflation_target']),-.25,.60)
    fx=b['fx']*(1+fxdep)
    rev_ratio=clip(p['revenue_ratio']+p['tax_gap_sensitivity']*gap+z('revenue_shock')+.22*commodity+taxadj,.03,.70)
    spend_ratio=clip(p['primary_spend_ratio']-.10*gap+z('spend_shock')-spadj,.04,.80)
    revenue=g*rev_ratio; direct=.44*revenue; indirect=.42*revenue; nontax=.14*revenue
    spend=g*spend_ratio; subsidies=.11*spend; social=.25*spend; infrastructure=.13*spend; defence=.09*spend; health=.14*spend; education=.13*spend; other=.15*spend
    primary=revenue-spend
    capb=primary/g-(p['tax_gap_sensitivity']+.10)*gap
    dom_open=b['dom_debt']; fx_open=b['fx_debt']; fx_reval=fx_open*fxdep; fx_adj=fx_open+fx_reval
    market_dom=clip(p['dom_coupon']+z('rate_shock')+.35*z('inflation_shock')+.25*z('slope_shock'),0,.40)
    market_fx=clip(p['fx_coupon']+.60*z('rate_shock')+.10*z('slope_shock'),0,.30)
    # opening debt reprices at float+amort share; blend recursively
    rd=p['dom_float']+(1-p['dom_float'])/p['dom_tenor']; rf=p['fx_float']+(1-p['fx_float'])/p['fx_tenor']
    dc=b['dom_cost']+rd*(market_dom-b['dom_cost']);fc=b['fx_cost']+rf*(market_fx-b['fx_cost'])
    interest=dom_open*dc+fx_adj*fc
    deficit=interest-primary
    crystallised=b['gdp']*p['contingent_ratio']*s.get('crystal_fraction',0) if t==1 else 0
    # stock-flow adjustments: other is a cash use; FX valuation is strictly noncash
    other_sfa=g*p['other_sfa_ratio']; cash_sfa=other_sfa+crystallised
    md=dom_open/p['dom_tenor'];mf=fx_adj/p['fx_tenor']; maturity=md+mf
    raw_need=maturity+deficit+cash_sfa
    gfn=np.maximum(0,raw_need); surplus=np.maximum(0,-raw_need)
    market=gfn*clip(p['market_capacity']-z('market_loss'),0,1); funding_gap=gfn-market
    newfx=market*p['new_fx_share'];newdom=market-newfx
    # gap is an explicit hypothetical domestic backstop/arrears. No market-access assumption implied.
    dom_close=dom_open-md+newdom+funding_gap;fx_close=fx_adj-mf+newfx
    debt=dom_close+fx_close;liquid=b['liquid']+surplus;net=debt-liquid
    ca=g*(p['ca_ratio']+.60*commodity+.10*fxdep-.15*(growth-p['potential_growth']))
    imports=g*p['import_ratio']*(1+.15*fxdep)
    privateflow=g*(p['private_capital_ratio']+z('capital_flow_shock'))/fx
    govflow=(newfx-mf)/fx
    reserve_unfloored=b['reserves']+ca/fx+privateflow+govflow
    external_gap=np.maximum(0,-reserve_unfloored);reserves=np.maximum(0,reserve_unfloored)
    private_debt=g*p['private_ext_ratio']/fx; external_debt=fx_close/fx+private_debt
    short_ext=fx_close/p['fx_tenor']/fx+private_debt*p['private_st_share']
    debt_ratio=debt/g;interest_rev=interest/revenue;gfn_ratio=gfn/g
    # exact stabilising balance where no surplus accumulates; ratio target = prior gross debt/GDP
    stabilising=(interest+fx_reval+cash_sfa-(dom_open+fx_open)*nom)/g
    # explicit normalized score 0..100; higher = more vulnerable; heuristic thresholds only
    debt_score=clip((debt_ratio-.3)/1.2,0,1)
    afford_score=clip(interest_rev/.35,0,1)
    refi_score=clip(gfn_ratio/.30,0,1)
    reserve_cover=np.divide(reserves,short_ext,out=np.zeros_like(np.asarray(reserves,dtype=float)),where=np.asarray(short_ext)>0)
    liquidity_score=clip(1-reserve_cover/1.5,0,1)
    macro_score=clip((abs(infl-p['inflation_target'])+abs(growth-p['potential_growth']))/.12,0,1)
    contingent_score=clip(p['contingent_ratio']/.30,0,1)
    score=100*(.25*debt_score+.20*afford_score+.20*refi_score+.15*liquidity_score+.10*macro_score+.10*contingent_score)
    o=dict(year=year,gdp=g,real_gdp=real,real_growth=growth,inflation=infl,nominal_growth=nom,output_gap=gap,unemployment=unemployment,policy_rate=clip(p['policy_rate']+z('rate_shock'),0,.40),fx=fx,fx_depreciation=fxdep,revenue=revenue,direct_tax=direct,indirect_tax=indirect,non_tax=nontax,primary_spend=spend,subsidies=subsidies,social=social,infrastructure=infrastructure,defence=defence,health=health,education=education,other_spend=other,primary_balance=primary,primary_balance_gdp=primary/g,cyclically_adjusted_pb=capb,open_dom=dom_open,open_fx=fx_open,fx_revaluation=fx_reval,dom_cost=dc,fx_cost=fc,market_dom_rate=market_dom,market_fx_rate=market_fx,interest=interest,overall_deficit=deficit,deficit_gdp=deficit/g,crystallised=crystallised,other_sfa=other_sfa,cash_sfa=cash_sfa,dom_maturity=md,fx_maturity=mf,maturity=maturity,gfn=gfn,gfn_gdp=gfn_ratio,market_funding=market,funding_gap=funding_gap,new_dom=newdom,new_fx=newfx,surplus_cash=surplus,dom_debt=dom_close,fx_debt=fx_close,gross_debt=debt,liquid=liquid,net_debt=net,debt_gdp=debt_ratio,net_debt_gdp=net/g,interest_revenue=interest_rev,interest_growth_diff=(interest/(dom_open+fx_adj))-nom,stabilising_pb_gdp=stabilising,primary_adjustment_gap=stabilising-primary/g,ca=ca,ca_gdp=ca/g,imports=imports,private_capital_rcu=privateflow,gov_financial_flow_rcu=govflow,reserves=reserves,reserve_open=b['reserves'],external_gap_rcu=external_gap,external_debt_rcu=external_debt,short_external_rcu=short_ext,reserve_to_short_debt=reserve_cover,import_months=reserves/(imports/fx)*12,debt_score=debt_score,afford_score=afford_score,refi_score=refi_score,liquidity_score=liquidity_score,macro_score=macro_score,contingent_score=contingent_score,risk_score=score,stock_flow_residual=debt-(dom_open+fx_open+fx_reval+deficit+cash_sfa+surplus),financing_residual=gfn-market-funding_gap,bop_residual=reserves-(b['reserves']+ca/fx+privateflow+govflow+external_gap))
    end={k:o[k] for k in ['gdp','real_gdp','dom_debt','fx_debt','fx','reserves','liquid','dom_cost','fx_cost','output_gap','unemployment']}
    return end,o
def run(p,b,s,horizon=20):
    validate(p,s);out=[]
    for t in range(1,horizon+1):
        b,o=step(p,b,s,t,2026+t);out.append(o)
    return out
def ns(t,b0,b1,b2,tau):
    t=np.asarray(t,dtype=float);x=t/tau;a=-np.expm1(-x)/x;return b0+b1*a+b2*(a-np.exp(-x))
def price(face,coupon,tenor,y,kind='Fixed',infl=0,ref=0,spread=0):
    # annual payment; bills one half-year zero coupon; indexed cashflows at expected inflation
    ts=np.array([tenor]) if tenor<1 else np.arange(1,int(tenor)+1,dtype=float)
    if kind in ['Bill','Zero']:cash=np.zeros(len(ts))
    elif kind=='Floating':cash=np.full(len(ts),face*max(0,ref+spread))
    else:cash=np.full(len(ts),face*coupon)
    cash[-1]+=face
    if kind=='Inflation linked':cash=cash*(1+infl)**ts
    return float(np.sum(cash/(1+y)**ts))
def main():
    rng=np.random.default_rng(SEED);hist=[];base_states={};bondrows=[];curve=[];reprices=[];mats=[];curve_params=[]
    scenarios.to_csv(D/'scenarios.csv',index=False)
    for p in pars:
        b=start(p)
        for year in range(2012,2027):
            shock=zero|dict(growth_shock=float(rng.normal(0,.009)),inflation_shock=float(rng.normal(0,.006)),rate_shock=float(rng.normal(0,.004)),fx_shock=float(rng.normal(0,.015)),commodity_shock=float(rng.normal(0,.05)),capital_flow_shock=float(rng.normal(0,.006)))
            b,o=step(p,b,shock,year-2011,year,True);hist.append(dict(economy_id=p['economy_id'],**o))
        # 24 bonds/economy, face in denomination bn; exact opening bucket allocations.
        for bucket,balance in [('LCU',b['dom_debt']),('RCU',b['fx_debt']/b['fx'])]:
            count=12; weights=rng.dirichlet(np.ones(count)*2);profile=p['policy_rate'] if bucket=='LCU' else .025+.3*p['policy_rate']
            b0=profile+.018;b1=-.012;b2=.008;tau=2.3;curve_params.append(dict(economy_id=p['economy_id'],denomination=bucket,beta0=b0,beta1=b1,beta2=b2,tau=tau,credit_spread=.006+.15*p['policy_rate']))
            for j in range(count):
                kind=['Bill','Fixed','Floating','Inflation linked','Zero','Fixed','Fixed','Floating','Fixed','Zero','Fixed','Fixed'][j]
                tenor=[.5,2,3,5,7,8,10,12,15,20,4,6][j]
                face=balance*weights[j];y=float(ns(tenor,b0,b1,b2,tau))+.006+.15*p['policy_rate']
                coupon=0 if kind in ['Bill','Zero'] else max(0,y+rng.normal(0,.007))
                spread=max(0,coupon-profile) if kind=='Floating' else 0
                cpn=profile+spread if kind=='Floating' else coupon
                ip=p['inflation_target'] if bucket=='LCU' else .02
                px=price(face,coupon,tenor,y,kind,ip,profile,spread);h=.0001
                up=price(face,coupon,tenor,y+h,kind,ip,profile,spread);dn=price(face,coupon,tenor,y-h,kind,ip,profile,spread)
                dur=(dn-up)/(2*h*px);conv=(up+dn-2*px)/(px*h*h); fxconv=b['fx'] if bucket=='RCU' else 1
                # zero coupon amortised effective cost; approximate using yield. Linked coupon nominal proxy inflation plus real coupon.
                effective=y if kind in ['Bill','Zero'] else (1+cpn)*(1+ip)-1 if kind=='Inflation linked' else cpn
                bid=f"{p['economy_id']}-{bucket}-{j+1:02}"
                bondrows.append(dict(bond_id=bid,economy_id=p['economy_id'],denomination=bucket,instrument=kind,tenor=tenor,maturity_year=2026+int(np.ceil(tenor)),face_bn=face,face_lcu=face*fxconv,coupon=coupon,reference_rate=profile,float_spread=spread,expected_inflation=ip,yield_rate=y,effective_cost=effective,price_bn=px,price_lcu=px*fxconv,modified_duration=dur,convexity=conv,dv01_bn=(dn-up)/2,annual_coupon_lcu=face*cpn*fxconv))
                for label,level,slope in [('Parallel +100bp',.01,0),('Parallel -100bp',-.01,0),('Steepening',0,.02),('Flattening',0,-.02),('Inversion',.03,-.06)]:
                    dy=level+slope*(tenor/20-.5)
                    sy=max(-.005,y+dy);newref=max(0,profile+level-.5*slope)
                    pv=price(face,coupon,tenor,sy,kind,ip,newref,spread)
                    reprices.append(dict(bond_id=bid,economy_id=p['economy_id'],scenario=label,base_price_bn=px,stressed_price_bn=pv,price_change_lcu=(pv-px)*fxconv,stressed_yield=sy))
            for t in [.25,.5,1,2,3,5,7,10,15,20,30]:
                y=float(ns(t,b0,b1,b2,tau))
                for label,dl,ds in [('Base',0,0),('Parallel +100bp',.01,0),('Parallel -100bp',-.01,0),('Steepening',0,.02),('Flattening',0,-.02),('Inversion',.03,-.06)]:
                    curve.append(dict(economy_id=p['economy_id'],denomination=bucket,scenario=label,tenor=t,zero_rate=y+dl+ds*(t/20-.5),credit_spread=.006+.15*p['policy_rate'],sovereign_yield=y+dl+ds*(t/20-.5)+.006+.15*p['policy_rate']))
        base_states[p['economy_id']]=b
    bonds=pd.DataFrame(bondrows);cp=pd.DataFrame(curve_params)
    # portfolio snapshot feeds forecast effective coupons, floating shares and weighted average maturity
    for p in pars:
        b=base_states[p['economy_id']]
        for bucket,prefix in [('LCU','dom'),('RCU','fx')]:
            q=bonds[(bonds.economy_id==p['economy_id'])&(bonds.denomination==bucket)]
            w=q.face_lcu/q.face_lcu.sum()
            p[prefix+'_tenor']=float((q.tenor*w).sum())
            p[prefix+'_coupon']=float((q.effective_cost*w).sum())
            p[prefix+'_float']=float(w[q.instrument=='Floating'].sum())
            b[prefix+'_cost']=p[prefix+'_coupon']
        p['new_fx_share']=b['fx_debt']/(b['dom_debt']+b['fx_debt'])
    write(pd.DataFrame(pars),'economy_inputs');write(hist,'historical_macro');write([dict(economy_id=k,**v) for k,v in base_states.items()],'opening_states')
    write(contingent,'contingent_exposures');write(bonds,'bond_universe');write(cp,'curve_parameters');write(curve,'yield_curves');write(reprices,'bond_repricing')
    for (id,yr),q in bonds.groupby(['economy_id','maturity_year']):mats.append(dict(economy_id=id,maturity_year=yr,face_lcu=q.face_lcu.sum(),foreign_face_lcu=q.loc[q.denomination=='RCU','face_lcu'].sum()))
    write(mats,'bond_maturities')
    port=[]
    for id,q in bonds.groupby('economy_id'):
        w=q.face_lcu/q.face_lcu.sum(); mw=q.price_lcu/q.price_lcu.sum()
        port.append(dict(economy_id=id,face_lcu=q.face_lcu.sum(),market_value_lcu=q.price_lcu.sum(),wam=(w*q.tenor).sum(),borrowing_cost=(w*q.effective_cost).sum(),modified_duration=(mw*q.modified_duration).sum(),convexity=(mw*q.convexity).sum(),fx_share=w[q.denomination=='RCU'].sum(),floating_share=w[q.instrument=='Floating'].sum(),maturing_1y=q.loc[q.tenor<=1,'face_lcu'].sum(),annual_coupon_lcu=q.annual_coupon_lcu.sum()))
    write(port,'bond_portfolio')
    records=[];summ=[];tests=[]
    def check(group,case,expected,actual,tol=1e-7):
        expected=float(expected);actual=float(actual);tests.append(dict(case_id=f'V{len(tests)+1:07}',group=group,description=case,expected=expected,actual=actual,tolerance=tol,status='PASS' if abs(expected-actual)<=tol else 'FAIL'))
    for p in pars:
        id=p['economy_id'];b=base_states[id]
        for s in scenarios.to_dict('records'):
            out=run(p,b,s);r=pd.DataFrame(out)
            for q in out:records.append(dict(economy_id=id,scenario_id=s['scenario_id'],**q))
            last=out[-1];first=out[0]
            summ.append(dict(economy_id=id,scenario_id=s['scenario_id'],debt_gdp_y1=first['debt_gdp'],debt_gdp_y5=out[4]['debt_gdp'],debt_gdp_y20=last['debt_gdp'],deficit_gdp_y5=out[4]['deficit_gdp'],peak_gfn_gdp=r.gfn_gdp.max(),peak_debt_gdp=r.debt_gdp.max(),min_import_months=r.import_months.min(),total_funding_gap=r.funding_gap.sum(),total_external_gap_rcu=r.external_gap_rcu.sum(),interest_y5=out[4]['interest'],debt_service_y5=out[4]['interest']+out[4]['maturity'],risk_score_y5=out[4]['risk_score'],reserve_y5=out[4]['reserves'],stabilising_pb_y5=out[4]['stabilising_pb_gdp']))
            for i,q in enumerate(out):
                tag=f"{id}/{s['scenario_id']}/{q['year']}";pr=b if i==0 else out[i-1];opening=pr['dom_debt']+pr['fx_debt']
                check('Debt bridge',tag,opening+q['fx_revaluation']+q['overall_deficit']+q['cash_sfa']+q['surplus_cash'],q['gross_debt'],1e-6)
                check('Cash financing',tag,q['gfn'],q['market_funding']+q['funding_gap'],1e-6)
                check('Budget revenue',tag,q['revenue'],q['direct_tax']+q['indirect_tax']+q['non_tax'],1e-6)
                check('Budget expenses',tag,q['primary_spend'],sum(q[k] for k in ['subsidies','social','infrastructure','defence','health','education','other_spend']),1e-6)
                check('BOP bridge',tag,q['reserves'],pr['reserves']+q['ca']/q['fx']+q['private_capital_rcu']+q['gov_financial_flow_rcu']+q['external_gap_rcu'],1e-6)
                check('GDP recursion',tag,pr['gdp']*(1+q['real_growth'])*(1+q['inflation']),q['gdp'],1e-6)
                check('Deficit',tag,q['interest']+q['primary_spend']-q['revenue'],q['overall_deficit'],1e-6)
    projection=pd.DataFrame(records);write(projection[projection.scenario_id=='S00'],'base_projections');write(projection,'stress_annual');write(summ,'stress_summary')
    for p in pars:
        id=p['economy_id'];b=base_states[id];q=bonds[bonds.economy_id==id]
        check('Bond face',id,b['dom_debt']+b['fx_debt'],q.face_lcu.sum(),1e-7)
        for s in [{'market_loss':-1},{'market_loss':1.1},{'crystal_fraction':1.1}]:
            try:run(p,b,s);actual=0
            except ValueError:actual=1
            check('Invalid input',id+str(s),1,actual,0)
        for s,k in [(zero,'funding_gap'),(zero|{'crystal_fraction':0},'crystallised')]:
            check('Zero boundary',id+k,0,run(p,b,s)[0][k],1e-8)
    for a in bonds.itertuples(index=False):
        # independently price via explicit loop, inspect zero coupon formula separately
        t=np.array([a.tenor]) if a.tenor<1 else np.arange(1,int(a.tenor)+1)
        c=0 if a.instrument in ['Bill','Zero'] else a.reference_rate+a.float_spread if a.instrument=='Floating' else a.coupon
        val=sum((a.face_bn*c+(a.face_bn if n==len(t)-1 else 0))*((1+a.expected_inflation)**tt if a.instrument=='Inflation linked' else 1)/(1+a.yield_rate)**tt for n,tt in enumerate(t))
        check('Bond price',a.bond_id,val,a.price_bn,1e-7)
        if a.instrument in ['Bill','Zero']:check('Zero price',a.bond_id,a.face_bn/(1+a.yield_rate)**a.tenor,a.price_bn,1e-7)
    # Policy optimization: discrete new debt composition / amortization policy proxy, 5y risk horizon.
    opt=[];policy=[];best=[]
    for p in pars:
        id=p['economy_id'];b=base_states[id]
        for tenor,foreign,floating in product([4,6,8,10,12],[0,.15,.30,.45],[.05,.20,.35]):
            pp=p|dict(dom_tenor=tenor,fx_tenor=tenor+1,new_fx_share=foreign,dom_float=floating,fx_float=floating,dom_coupon=max(0,p['dom_coupon']+.001*(tenor-p['dom_tenor'])-.004*(floating-p['dom_float'])),fx_coupon=max(0,p['fx_coupon']+.001*(tenor-p['fx_tenor'])))
            r=pd.DataFrame(run(pp,b,zero,5));stress=pd.DataFrame(run(pp,b,zero|dict(rate_shock=.025,fx_shock=.20,market_loss=.15),5))
            peak=float(r.gfn_gdp.max());fxshare=float(r.iloc[-1].fx_debt/r.iloc[-1].gross_debt);cost=float(r.interest.sum()/r.gdp.sum())
            feasible=int(peak<=.25 and fxshare<=.45 and float(stress.funding_gap.sum()/stress.gdp.sum())<=.06)
            opt.append(dict(economy_id=id,tenor=tenor,new_fx_share=foreign,floating_share=floating,mean_interest_gdp=cost,peak_gfn_gdp=peak,terminal_fx_share=fxshare,stress_gap_gdp=float(stress.funding_gap.sum()/stress.gdp.sum()),objective=cost+.10*peak,feasible=feasible))
        for tax,sp in product(np.arange(0,.051,.01),np.arange(0,.051,.01)):
            r=pd.DataFrame(run(p,b,zero|dict(tax_adjust=tax,spend_adjust=sp),5));last=r.iloc[-1]
            stable=int(last.debt_gdp<=r.iloc[-2].debt_gdp+1e-8 and last.debt_gdp<=(b['dom_debt']+b['fx_debt'])/b['gdp'])
            feasible=int(stable and last.real_growth>=.005 and tax+sp<=.08)
            policy.append(dict(economy_id=id,tax_adjust=tax,spend_adjust=sp,total_adjust=tax+sp,terminal_debt_gdp=last.debt_gdp,terminal_growth=last.real_growth,stable=stable,feasible=feasible,objective=tax+sp+.1*sp))
    od=pd.DataFrame(opt);pdpol=pd.DataFrame(policy);write(od,'debt_optimization_grid');write(pdpol,'fiscal_optimization_grid')
    for id in base_states:
        for kind,df in [('Debt mix',od),('Fiscal adjustment',pdpol)]:
            q=df[(df.economy_id==id)&(df.feasible==1)].sort_values('objective')
            best.append(dict(economy_id=id,optimization=kind,status='FEASIBLE' if len(q) else 'INFEASIBLE',**({k:v for k,v in q.iloc[0].to_dict().items() if k!='economy_id'} if len(q) else {})))
    write(best,'optimization_best')
    # MC: representative emerging economy SOV03, persistent shocks using latent-factor correlation
    p=pars[2];b=base_states[p['economy_id']];rng=np.random.default_rng(MC_SEED)
    drivers=['growth','inflation','rate','fx','commodity','revenue','capital_flow']
    loads=np.array([-.55,.5,.65,.60,-.45,-.6,-.55]);corr=np.outer(loads,loads)+np.diag(1-loads**2)
    L=np.linalg.cholesky(corr);z=rng.standard_normal((NPATH,7))@L.T
    sig=np.array([.025,.025,.018,.15,.25,.018,.035]);x=z*sig
    shock=dict(zip(['growth_shock','inflation_shock','rate_shock','fx_shock','commodity_shock','revenue_shock','capital_flow_shock'],x.T))
    shock|=dict(market_loss=clip(.12+.10*z[:,2]+.08*z[:,3],0,.85),crystal_fraction=clip(.05+.06*z[:,2],0,.5))
    # same 20-year deterministic structural model for each correlated draw; decay as stress runs
    trajectories=run(p,b,shock);fields=['debt_gdp','deficit_gdp','gfn_gdp','reserves','import_months','funding_gap','external_gap_rcu','primary_adjustment_gap']
    fan=[];sample=[];mc_records={}
    for k in fields:
        xx=np.stack([np.broadcast_to(o[k],(NPATH,)) for o in trajectories],axis=1)
        for t in range(20):
            qq=np.quantile(xx[:,t],[.01,.05,.25,.5,.75,.95,.99]);fan.append(dict(economy_id=p['economy_id'],year=2027+t,metric=k,p01=qq[0],p05=qq[1],p25=qq[2],p50=qq[3],p75=qq[4],p95=qq[5],p99=qq[6],mean=xx[:,t].mean()))
        mc_records[k+'_y5']=xx[:,4];mc_records[k+'_y20']=xx[:,-1];mc_records[k+'_peak']=xx.max(axis=1);mc_records[k+'_min']=xx.min(axis=1)
        if k=='debt_gdp':mc_records['stable_y20']=(xx[:,-1]<=xx[:,-2]).astype(int)
        if k in ['funding_gap','external_gap_rcu']:mc_records[k+'_total']=xx.sum(axis=1)
    mc=pd.DataFrame(dict(path_id=np.arange(1,NPATH+1),**{k:np.broadcast_to(v,(NPATH,)) for k,v in shock.items()},**mc_records))
    write(mc,'mc_paths');write(fan,'mc_fan');write(pd.DataFrame(corr,columns=drivers).assign(driver=drivers)[['driver']+drivers],'mc_correlation')
    y5=mc.debt_gdp_y5;var=np.quantile(y5,.95)
    stats=dict(economy_id=p['economy_id'],paths=NPATH,seed=MC_SEED,prob_funding_gap=float((mc.funding_gap_total>1e-8).mean()),prob_external_gap=float((mc.external_gap_rcu_total>1e-8).mean()),prob_reserve_depletion=float((mc.reserves_min<1e-8).mean()),prob_stable_y20=float(mc.stable_y20.mean()),prob_debt_above_100_y5=float((y5>1).mean()),debt_gdp_y5_p95=var,debt_gdp_y5_es95=float(y5[y5>=var].mean()),debt_gdp_y5_median=float(y5.median()))
    write([stats],'mc_summary')
    check('MC count','paths',NPATH,len(mc),0);check('MC correlation','positive definite',1,int(np.linalg.eigvalsh(corr).min()>0),0)
    for j in range(0,NPATH,100):
        for t in [0,4,19]:
            for k in ['stock_flow_residual','financing_residual','bop_residual']:
                check('MC reconciliation',f'path {j+1}/year {2027+t}/{k}',0,np.broadcast_to(trajectories[t][k],(NPATH,))[j],1e-5)
    write(tests,'validation_cases',V)
    vv=pd.DataFrame(tests);print('Checks:',vv.status.value_counts().to_dict());print('MC',stats);print('Base',pd.DataFrame(summ).query("scenario_id=='S00'")[['economy_id','debt_gdp_y5','peak_gfn_gdp']].to_string(index=False))
if __name__=='__main__':main()
