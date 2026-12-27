import fs from 'node:fs/promises';
import {Workbook,SpreadsheetFile} from '@oai/artifact-tool';
const base=process.argv[2];const specs=JSON.parse(await fs.readFile(base+'/code/workbook_spec.json','utf8'));
const col=i=>{let s='';for(i++;i;i=Math.floor((i-1)/26))s=String.fromCharCode(65+(i-1)%26)+s;return s};
function fill(w,spec){
 const s=w.worksheets.getItem(spec.name),n=spec.headers.length,last=col(n),end=5+spec.rows.length;
 s.showGridLines=false;s.getRange('A:A').format.columnWidth=3;
 s.getRange('B2').values=[[spec.name+' | SOVRANA']];s.getRange('B2').format.font={name:'Arial',size:16,bold:true,color:'#203B62'};
 s.getRange('B3').values=[[spec.raw?'SYNTHETIC INPUT / PYTHON SNAPSHOT':'LIVE CALCULATION | LCU bn unless noted']];s.getRange('B3').format.font={name:'Arial',size:10,color:'#637A83'};
 s.getRange('B5:'+last+'5').values=[spec.headers];s.getRange('B5:'+last+'5').format={fill:'#203B62',font:{name:'Arial',size:10,color:'#FFFFFF',bold:true},horizontalAlignment:'center',verticalAlignment:'center',wrapText:true,rowHeight:34};
 let range=s.getRange('B6:'+last+end);
 range.values=spec.rows.map(row=>row.map(v=>typeof v==='string'&&v.startsWith('=')?null:v));
 range.format.font={name:'Arial',size:10,color:spec.raw?'#184DA0':'#1D313B'};range.format.rowHeight=15;
 for(let j=0;j<n;j++){
 let width=j===0?29:Math.max(16,Math.min(27,spec.headers[j].length+4));
 if(spec.name==='Start Here'&&j===1)width=110;
 if(spec.name==='Controls'&&j===2)width=55;
 if(spec.name==='Dashboard'&&j===2)width=35;
 if(spec.name==='Validation'&&j===2)width=45;
 s.getRange(col(j+1)+':'+col(j+1)).format.columnWidth=width;
 const rr=s.getRange(col(j+1)+'6:'+col(j+1)+end);
 if(j>0)rr.setNumberFormat('#,##0.0000;(#,##0.0000);0.0000');
 if(/(^|_)(irr|probability|rate|share|utilisation|inflation|wacc|mult|growth|discount)(_|$)/i.test(spec.headers[j]))rr.setNumberFormat('0.0000');
 }
 // Write formulas columnwise in contiguous groups to keep creation fast.
 for(let j=0;j<n;j++){
  let i=0;while(i<spec.rows.length){
   if(typeof spec.rows[i][j]!=='string'||!spec.rows[i][j].startsWith('=')){i++;continue;}
   let a=i;while(i<spec.rows.length&&typeof spec.rows[i][j]==='string'&&spec.rows[i][j].startsWith('='))i++;
   let rr=s.getRange(col(j+1)+(a+6)+':'+col(j+1)+(i+5));rr.formulas=spec.rows.slice(a,i).map(r=>[r[j]]);rr.format.font.color='#176A40';
  }
 }
 if(spec.name==='Dashboard'){s.getRange('C6:C7').format.fill='#FFE4B7';s.getRange('C6:C7').setNumberFormat('0');}
 s.freezePanes.freezeRows(5);
}
const w=Workbook.create({defaultFont:'Arial'});
for(let q of specs)w.worksheets.add(q.name);
for(let q of specs)fill(w,q);
w.calculationSettings={...w.calculationSettings,mode:'auto'};
w.recalculate();
console.log('BASE',w.worksheets.getItem('Dashboard').getRange('B6:D17').values);
console.log('CHECKS',w.worksheets.getItem('Checks').getRange('B6:D10').values);
let control=w.worksheets.getItem('Dashboard').getRange('C7');control.values=[[42]];w.recalculate();console.log('SCENARIO 42',w.worksheets.getItem('Dashboard').getRange('B6:C17').values);console.log('SCENARIO CHECKS',w.worksheets.getItem('Checks').getRange('B6:D10').values);control.values=[[1]];w.recalculate();
const file=await SpreadsheetFile.exportXlsx(w);await file.save(base+'/model/SOVRANA_Financial_Model.xlsx');
for(const nm of ['Dashboard','Forecast','Checks','Curve Model'])try{let b=await w.render({sheetName:nm,range:'A1:E17',scale:.9});await fs.mkdir(base+'/../previews',{recursive:true});await fs.writeFile(base+'/../previews/'+nm+'.png',new Uint8Array(await b.arrayBuffer()));}catch(e){console.log('render error',nm,String(e))}
const vs=JSON.parse(await fs.readFile(base+'/code/validation_spec.json','utf8'));
const v=Workbook.create({defaultFont:'Arial'});v.worksheets.add('Summary');v.worksheets.add('Validation');
fill(v,{name:'Summary',headers:['Metric','Value'],rows:[['Workbook sample',vs.length],['Pass',`=COUNTIF(Validation!H6:H${vs.length+5},"PASS")`],['Fail',`=COUNTIF(Validation!H6:H${vs.length+5},"FAIL")`],['Full tests','See validation_cases.csv'],['Method','Stock-flow, financing, external balance, instrument and input checks']]});
fill(v,{name:'Validation',headers:['Case ID','Group','Description','Expected','Actual','Tolerance','Status'],rows:vs.map((r,i)=>[...r.slice(0,6),`=IF(ABS(F${i+6}-E${i+6})<=G${i+6},"PASS","FAIL")`])});
v.worksheets.getItem('Validation').getRange('E6:G'+(vs.length+5)).setNumberFormat('0.000000000');
v.recalculate();console.log('VALIDATION',v.worksheets.getItem('Summary').getRange('B6:C10').values);
const vf=await SpreadsheetFile.exportXlsx(v);await vf.save(base+'/validation/SOVRANA_Validation.xlsx');
