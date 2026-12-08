/** @OnlyCurrentDoc */
const BRIDGE_VERSION = '0.3.0';
const EXPECTED_ID = '1voJaGXWLk--TPOv5Xs3-ApwFSjCiHVS_r6O-nKByBXQ';
const HEADERS = ['ID', 'Command', 'Status', 'Result', 'Processed UTC'];
const MAX_BATCH = 20;
const MAX_DATA_ROWS = 500;
const MAX_DATA_COLS = 20;

function queueSheet_() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  if (!ss || ss.getId() !== EXPECTED_ID) throw new Error('Wrong bound spreadsheet');
  const sheet = ss.getSheetByName('Commands');
  if (!sheet || JSON.stringify(sheet.getRange(1, 1, 1, 5).getValues()[0]) !== JSON.stringify(HEADERS)) {
    throw new Error('Queue schema mismatch');
  }
  return sheet;
}

const COMMANDS = ['PING','TIME_UTC','VERSION','SYSTEM_HEALTH','QUEUE_SUMMARY','LIST_SHEETS','GENERATE_REPORT','DATA_PROFILE','DATA_VALIDATE','DATA_SUMMARY'];

// Snapshot is taken before the current command's terminal status is written.
function summarizeQueue_(rows) {
  const counts = {total:0,pending:0,done:0,error:0,other:0};
  const byCommand = {};
  COMMANDS.concat(['UNKNOWN']).forEach(c => { byCommand[c] = {total:0,pending:0,done:0,error:0,other:0}; });
  rows.forEach(row => {
    if (!row.some(v => v !== '' && v != null)) return;
    const key = ({PENDING:'pending',DONE:'done',ERROR:'error'})[row[2]];
    const status = ['pending','done','error'].includes(key) ? key : 'other';
    const command = COMMANDS.includes(row[1]) ? row[1] : 'UNKNOWN';
    counts.total++; counts[status]++;
    byCommand[command].total++; byCommand[command][status]++;
  });
  return {counts,byCommand};
}


function dataType_(value, formula) {
  if (formula) return 'formula';
  if (value === '' || value == null || (typeof value === 'string' && !value.trim())) return 'blank';
  if (typeof value === 'number' && Number.isFinite(value)) return 'number';
  if (typeof value === 'string') return 'text';
  if (typeof value === 'boolean') return 'boolean';
  if (Object.prototype.toString.call(value) === '[object Date]') return 'date';
  return 'other';
}

// Fixed, bounded input; return aggregates and column positions, never raw cell values.
function analyzeData_(values, formulas) {
  const width = values[0].length;
  const issues = {invalidHeaders:0,duplicateHeaders:0,missingCells:0,formulaCells:0,emptyRows:0,otherCells:0};
  const seen = new Set();
  const columns = values[0].map((v,i) => {
    const literal = typeof v === 'string' && v.trim() && !formulas[0][i];
    if (!literal) issues.invalidHeaders++;
    else {
      const key = v.trim().toLowerCase();
      if (seen.has(key)) issues.duplicateHeaders++;
      seen.add(key);
    }
    if (formulas[0][i]) issues.formulaCells++;
    return {column:i+1,types:{blank:0,number:0,text:0,boolean:0,date:0,formula:0,other:0},numeric:{count:0,min:null,max:null,mean:null}};
  });
  let activeRows=0;
  for(let r=1;r<values.length;r++){
    const types=values[r].map((v,c)=>dataType_(v,formulas[r][c]));
    if(types.every(t=>t==='blank')) { issues.emptyRows++; continue; }
    activeRows++;
    types.forEach((t,c)=>{
      const col=columns[c];
      col.types[t]++;
      if(t==='blank') issues.missingCells++;
      if(t==='formula') issues.formulaCells++;
      if(t==='other') issues.otherCells++;
      if(t==='number'){
        const v=values[r][c], n=col.numeric;
        n.count++;
        n.min=n.min===null?v:Math.min(n.min,v);
        n.max=n.max===null?v:Math.max(n.max,v);
        n.mean=n.count===1?v:n.mean*((n.count-1)/n.count)+v/n.count;
      }
    });
  }
  columns.forEach(c=>{if(c.numeric.mean!==null&&!Number.isFinite(c.numeric.mean))c.numeric.mean=null;});
  return {activeRows,columns:width,issues,valid:activeRows>0&&Object.values(issues).every(x=>x===0),profiles:columns};
}

function readData_(sheet) {
  const data=sheet.getParent().getSheetByName('Data');
  if(!data) return {error:'Data sheet missing'};
  const rows=data.getLastRow(), cols=data.getLastColumn();
  if(rows<1||cols<1) return {error:'Data sheet has no header'};
  if(rows>MAX_DATA_ROWS+1||cols>MAX_DATA_COLS) return {error:'Data exceeds 500 rows or 20 columns'};
  const range=data.getRange(1,1,rows,cols);
  return analyzeData_(range.getValues(),range.getFormulas());
}

function executeCommand_(command, now, rows, sheet) {
  const result = value => ['DONE', typeof value === 'string' ? value : JSON.stringify(value), now];
  switch (command) {
    case 'PING': return result('PONG');
    case 'TIME_UTC': return result(now);
    case 'VERSION': return result(BRIDGE_VERSION);
    case 'SYSTEM_HEALTH': return result({
      runtimeVersion:BRIDGE_VERSION, checkedAtUtc:now,
      workerTriggers:ScriptApp.getProjectTriggers().filter(t => t.getHandlerFunction() === 'processCommands').length,
      maxBatch:MAX_BATCH, queue:summarizeQueue_(rows).counts
    });
    case 'QUEUE_SUMMARY': return result(summarizeQueue_(rows).counts);
    case 'LIST_SHEETS': {
      const tabs = sheet.getParent().getSheets();
      return result({total:tabs.length,names:tabs.slice(0,50).map(s=>s.getName()),truncated:tabs.length>50});
    }
    case 'GENERATE_REPORT': return result({runtimeVersion:BRIDGE_VERSION,asOfUtc:now,...summarizeQueue_(rows)});
    case 'DATA_PROFILE':
    case 'DATA_VALIDATE':
    case 'DATA_SUMMARY': {
      const data=readData_(sheet);
      if(data.error) return ['ERROR',data.error,now];
      const base={sheet:'Data',activeRows:data.activeRows,columns:data.columns};
      if(command==='DATA_PROFILE') return result({...base,profiles:data.profiles.map(c=>({column:c.column,types:c.types}))});
      if(command==='DATA_VALIDATE') return result({...base,valid:data.valid,issues:data.issues});
      return result({...base,numeric:data.profiles.map(c=>({column:c.column,...c.numeric}))});
    }
    default: return ['ERROR', 'Unknown command', now];
  }
}

// Optional pure self-test, no spreadsheet writes or trigger changes.
function selfTest() {
  const t = '2026-12-08T00:00:00.000Z';
  const rows = [['A','PING','DONE','PONG',t],['B','GENERATE_REPORT','PENDING','',''],['C','BAD','ERROR','Unknown command',t],['','','','','']];
  const assert = (ok,msg) => { if (!ok) throw new Error(msg); };
  const summary = summarizeQueue_(rows);
  assert(summary.counts.total===3 && summary.counts.done===1 && summary.counts.pending===1 && summary.counts.error===1,'counts');
  assert(summary.byCommand.UNKNOWN.error===1,'unknown grouping');
  assert(executeCommand_('PING',t,rows,null)[1]==='PONG','ping');
  assert(executeCommand_('TIME_UTC',t,rows,null)[1]===t,'time');
  assert(executeCommand_('INVALID',t,rows,null)[0]==='ERROR','reject');
  assert(JSON.parse(executeCommand_('QUEUE_SUMMARY',t,rows,null)[1]).total===3,'summary');
  assert(JSON.parse(executeCommand_('GENERATE_REPORT',t,rows,null)[1]).runtimeVersion==='0.3.0','version');
  assert(executeCommand_('VERSION',t,rows,null)[1]==='0.3.0','version command');
  assert(COMMANDS.includes('VERSION') && summarizeQueue_([['D','VERSION','DONE','0.3.0',t]]).byCommand.VERSION.done===1,'version registry');
  const fakeSheet={getParent:()=>({getSheets:()=>[{getName:()=> 'Commands'}]})};
  assert(JSON.parse(executeCommand_('LIST_SHEETS',t,rows,fakeSheet)[1]).names[0]==='Commands','list sheets');
  const values=[['Item','Group','Value','Note'],['A','X',10,'ok'],['B','X',20,'ok'],['C','Y',30,'ok'],['D','Y',40,'']];
  const formulas=values.map(r=>r.map(()=> ''));
  const dataRange={getValues:()=>values,getFormulas:()=>formulas};
  const mockData={getLastRow:()=>5,getLastColumn:()=>4,getRange:()=>dataRange};
  const mockQueue={getParent:()=>({getSheetByName:n=>n==='Data'?mockData:null})};
  const parsed=c=>JSON.parse(executeCommand_(c,t,rows,mockQueue)[1]);
  assert(parsed('DATA_PROFILE').activeRows===4,'profile rows');
  assert(parsed('DATA_PROFILE').profiles[2].types.number===4,'profile numeric type');
  assert(parsed('DATA_PROFILE').profiles[3].types.blank===1,'profile missing');
  assert(parsed('DATA_VALIDATE').valid===false && parsed('DATA_VALIDATE').issues.missingCells===1,'validation missing');
  const numeric=parsed('DATA_SUMMARY').numeric[2];
  assert(numeric.count===4&&numeric.min===10&&numeric.max===40&&numeric.mean===25,'numeric aggregates');
  assert(parsed('DATA_SUMMARY').numeric[0].count===0&&parsed('DATA_SUMMARY').numeric[0].mean===null,'non-numeric');
  const clean=analyzeData_([['x'],[1]],[[''],['']]);
  assert(clean.valid && clean.activeRows===1,'valid dataset');
  const bad=analyzeData_([['X',' x ',''],[1,2,3],['','','']],[['','',''],['','=1',''],['','','']]);
  assert(!bad.valid&&bad.issues.duplicateHeaders===1&&bad.issues.invalidHeaders===1,'header validation');
  assert(bad.issues.emptyRows===1&&bad.issues.formulaCells===1&&bad.profiles[1].numeric.count===0,'formula exclusion and empty row');
  assert(dataType_('   ','')==='blank'&&dataType_(false,'')==='boolean'&&dataType_(new Date(),'')==='date','typed cells');
  const missing={getParent:()=>({getSheetByName:()=>null})};
  assert(executeCommand_('DATA_PROFILE',t,rows,missing)[0]==='ERROR','missing data sheet');
  const oversized={getParent:()=>({getSheetByName:()=>({getLastRow:()=>502,getLastColumn:()=>4,getRange:()=>{throw new Error('must not read');}})})};
  assert(executeCommand_('DATA_PROFILE',t,rows,oversized)[0]==='ERROR','bounded read');
  assert(!analyzeData_([['x']],[['']]).valid,'header-only invalid');
  console.log('23 assertions passed');
}

function processCommands() {
  const lock = LockService.getScriptLock();
  if (!lock.tryLock(1000)) return;
  try {
    const sheet = queueSheet_();
    const count = sheet.getLastRow() - 1;
    if (count <= 0) return;
    const range = sheet.getRange(2, 1, count, 5);
    const rows = range.getValues();
    const formulas = range.getFormulas();
    const seen = new Map();
    rows.forEach(row => {
      if (typeof row[0] === 'string' && row[0]) {
        seen.set(row[0], (seen.get(row[0]) || 0) + 1);
      }
    });
    let processed = 0;
    for (let i = 0; i < rows.length && processed < MAX_BATCH; i++) {
      const [id, command, status, result, timestamp] = rows[i];
      if (status !== 'PENDING') continue;
      // Never execute formulas, malformed IDs, duplicates or pre-filled output.
      const now = new Date().toISOString();
      let output;
      if (formulas[i].some(Boolean) || typeof id !== 'string' ||
          !/^[A-Za-z0-9_-]{1,80}$/.test(id) || seen.get(id) !== 1 ||
          result !== '' || timestamp !== '') {
        output = ['ERROR', 'Invalid or duplicate queue entry', now];
      } else {
        try {
          output = executeCommand_(command, now, rows, sheet);
        } catch (err) {
          output = ['ERROR', 'Command execution failed', now];
        }
      }
      const target = sheet.getRange(i + 2, 1, 1, 5);
      if (JSON.stringify(target.getValues()[0]) !== JSON.stringify(rows[i]) ||
          JSON.stringify(target.getFormulas()[0]) !== JSON.stringify(formulas[i])) continue;
      // Enforce literal text even when future rows are added to the grid.
      sheet.getRange(i + 2, 4, 1, 2).setNumberFormat('@');
      sheet.getRange(i + 2, 3, 1, 3).setValues([output]);
      rows[i] = [id, command, ...output];
      processed++;
    }
    SpreadsheetApp.flush();
  } finally {
    lock.releaseLock();
  }
}

function install() {
  const sheet = queueSheet_();
  processCommands();
  const existing = ScriptApp.getProjectTriggers().filter(
    t => t.getHandlerFunction() === 'processCommands');
  if (!existing.length) ScriptApp.newTrigger('processCommands').timeBased().everyMinutes(5).create();
  sheet.getParent().getSheetByName('Guide').getRange('B2')
    .setValue('Installed v0.3.0; verify SYSTEM_HEALTH via scheduled execution');
}

function uninstall() {
  const sheet = queueSheet_();
  ScriptApp.getProjectTriggers().filter(t => t.getHandlerFunction() === 'processCommands')
    .forEach(t => ScriptApp.deleteTrigger(t));
  sheet.getParent().getSheetByName('Guide').getRange('B2').setValue('Trigger removed by owner');
}
