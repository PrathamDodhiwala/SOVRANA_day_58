"""Read-only verification of exported CSV and workbook caches."""
from pathlib import Path
import pandas as pd,numpy as np
from openpyxl import load_workbook
P=Path(__file__).resolve().parents[1];D=P/'data'
w=load_workbook(P/'model/SOVRANA_Financial_Model.xlsx',read_only=True,data_only=True)
z=load_workbook(P/'model/SOVRANA_Financial_Model.xlsx',read_only=True,data_only=False)
assert len(w.sheetnames)==46
base=pd.read_csv(D/'base_projections.csv').query("economy_id=='SOV03'")
ws=w['Forecast']; headers=[c.value for c in ws[5]][1:]
rows=list(ws.iter_rows(min_row=6,max_row=25,min_col=2,max_col=len(headers)+1,values_only=True))
xl=pd.DataFrame(rows,columns=headers)
calc=base[headers].reset_index(drop=True)
assert np.allclose(xl.astype(float),calc.astype(float),rtol=1e-9,atol=1e-6)
assert all(c[0]=='PASS' for c in w['Checks'].iter_rows(min_row=6,max_row=25,min_col=7,max_col=7,values_only=True))
err=[];forms=0
for ws in w:
 for row in ws.iter_rows():
  for c in row:
   if c.data_type=='e':err.append((ws.title,c.coordinate,c.value))
for ws in z:
 for row in ws.iter_rows():
  forms+=sum(c.data_type=='f' for c in row)
assert not err,err[:5]
v=pd.read_csv(P/'validation/validation_cases.csv')
assert len(v)>=1000 and (v.status=='PASS').all()
assert (abs(v.expected-v.actual)<=v.tolerance+1e-7).all()
vw=load_workbook(P/'validation/SOVRANA_Validation.xlsx',read_only=True,data_only=True)
assert vw['Summary']['C7'].value==2419 and vw['Summary']['C8'].value==0
assert len(pd.read_csv(D/'bond_universe.csv'))==384
assert len(pd.read_csv(D/'historical_macro.csv'))==240
assert len(pd.read_csv(D/'stress_annual.csv'))==13760
assert len(pd.read_csv(D/'mc_paths.csv'))==30000
print(f'PASS: {len(w.sheetnames)} sheets, {forms} formulas, {len(headers)*20} Caldran base workbook/CSV cell comparisons, 20 live bridge checks, no cached Excel error cells.')
print(f'PASS: {len(v)} Python checks; 2419 Excel validation sample cases; data counts confirmed.')
