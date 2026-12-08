/** @OnlyCurrentDoc */
const BRIDGE_VERSION = '0.1.0';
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

function executeCommand_(command, now) {
  switch (command) {
    case 'PING': return ['DONE', 'PONG', now];
    case 'TIME_UTC': return ['DONE', now, now];
    default: return ['ERROR', 'Unknown command', now];
  }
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
        output = executeCommand_(command, now);
      }
      const target = sheet.getRange(i + 2, 1, 1, 5);
      if (JSON.stringify(target.getValues()[0]) !== JSON.stringify(rows[i]) ||
          JSON.stringify(target.getFormulas()[0]) !== JSON.stringify(formulas[i])) continue;
      sheet.getRange(i + 2, 3, 1, 3).setValues([output]);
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
    .setValue('Installed; verify PING and next scheduled execution');
}

function uninstall() {
  const sheet = queueSheet_();
  ScriptApp.getProjectTriggers().filter(t => t.getHandlerFunction() === 'processCommands')
    .forEach(t => ScriptApp.deleteTrigger(t));
  sheet.getParent().getSheetByName('Guide').getRange('B2').setValue('Trigger removed by owner');
}
