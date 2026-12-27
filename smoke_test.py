import json,sys
from urllib.request import urlopen,Request
from urllib.error import HTTPError
port=int(sys.argv[1]) if len(sys.argv)>1 else 8058
root=f'http://127.0.0.1:{port}'
def call(path,q=None):
 return json.load(urlopen(Request(root+path,data=None if q is None else json.dumps(q).encode(),headers={'Content-Type':'application/json'})))
def reject(q):
 try:call('/api/calculate',q)
 except HTTPError as e:assert e.code==400
 else:raise AssertionError('Invalid input accepted')
d=call('/api/initial');assert len(d['economies'])==16 and len(d['scenarios'])==43 and len(d['bond_universe'])==384
assert sum(x['values'] for x in d['replay'])==1185376 and sum(x['failed'] for x in d['replay'])==0
r=call('/api/calculate',{'economy_id':'SOV12','scenario_id':'S41'});assert len(r['annual'])==20 and r['summary']['total_funding_gap']>0
r=call('/api/calculate',{'economy_id':'SOV03','scenario_id':'S28'});assert r['annual'][0]['market_funding']==0
reject({'overrides':{'market_loss':1.1}});reject({'economy_overrides':{'new_fx_share':-1}});reject({'economy_id':'UNKNOWN'})
a=call('/api/simulate',{'paths':1000,'seed':42});b=call('/api/simulate',{'paths':1000,'seed':42});assert a==b and len(a['fan'])==160
o=call('/api/optimise',{'economy_id':'SOV03'});assert len(o['debt'])==60 and len(o['fiscal'])==36
v=call('/api/pricing',{'economy_id':'SOV03','parallel':.01});assert len(v['bonds'])==24 and sum(x['change_lcu'] for x in v['bonds'])<0
assert 'SOVRANA' in urlopen(root).read().decode()
print('PASS: all forecasts & prices replayed, severe scenario, loss of market access, input rejection, deterministic simulation, optimisation, bond repricing and HTML.')
