/** @OnlyCurrentDoc */
const BRIDGE_VERSION = '0.2.1';
const EXPECTED_ID = '1voJaGXWLk--TPOv5Xs3-ApwFSjCiHVS_r6O-nKByBXQ';
const HEADERS = ['ID', 'Command', 'Status', 'Result', 'Processed UTC'];
const MAX_BATCH = 20;

function queueSheet_() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  if (!ss || ss.getId() !== EXPECTED_ID) throw new Error('Wrong bound spreadsheet');
  const sheet = ss.getSheetByName('Commands');
  if (!sheet || JSON.stringify(sheet.getRange(1, 1, 1, 5).getValues()[0]) !== JSON.stringify(HEADERS)) {
    throw new Error('Queue schema mismatch');
  }
  return sheet;
}

const COMMANDS = ['PING','TIME_UTC','VERSION','SYSTEM_HEALTH','QUEUE_SUMMARY','LIST_SHEETS','GENERATE_REPORT'];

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
  assert(JSON.parse(executeCommand_('GENERATE_REPORT',t,rows,null)[1]).runtimeVersion==='0.2.1','version');
  assert(executeCommand_('VERSION',t,rows,null)[1]==='0.2.1','version command');
  assert(COMMANDS.includes('VERSION') && summarizeQueue_([['D','VERSION','DONE','0.2.1',t]]).byCommand.VERSION.done===1,'version registry');
  const fakeSheet={getParent:()=>({getSheets:()=>[{getName:()=> 'Commands'}]})};
  assert(JSON.parse(executeCommand_('LIST_SHEETS',t,rows,fakeSheet)[1]).names[0]==='Commands','list sheets');
  console.log('10 assertions passed');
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
        output = executeCommand_(command, now, rows, sheet);
      }
      const target = sheet.getRange(i + 2, 1, 1, 5);
      if (JSON.stringify(target.getValues()[0]) !== JSON.stringify(rows[i]) ||
          JSON.stringify(target.getFormulas()[0]) !== JSON.stringify(formulas[i])) continue;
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
    .setValue('Installed v0.2.1; verify SYSTEM_HEALTH via scheduled execution');
}

function uninstall() {
  const sheet = queueSheet_();
  ScriptApp.getProjectTriggers().filter(t => t.getHandlerFunction() === 'processCommands')
    .forEach(t => ScriptApp.deleteTrigger(t));
  sheet.getParent().getSheetByName('Guide').getRange('B2').setValue('Trigger removed by owner');
}
