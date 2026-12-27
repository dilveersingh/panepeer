const assert = require('node:assert/strict');
const { test } = require('node:test');
const { summarize, rows } = require('../vscode/view');
const data = { sessions: [{name:'api',unread:2}], files:[{name:'api',file:'x.py',seconds:60}],
  tasks:[{title:'$(alert)\nunsafe',priority:'high',blocked_by:['id']}] };
test('status reflects current counts', () => {
  assert.equal(summarize(data),'$(organization) 1  $(mail) 2  $(lock) 1');
});
test('labels are inert and dependencies visible', () => {
  const list = rows(data);
  assert.equal(list.length,3);
  assert.equal(list[1].description, 'high · blocked');
  assert.doesNotMatch(list[1].label,/\$\(alert\)|\n/);
});
