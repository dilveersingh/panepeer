'use strict';
const clean = value => String(value).replace(/[\x00-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]/g,' ').replace(/\$\(/g,'＄(');

exports.summarize = ({ sessions, files }) => {
  const unread = sessions.reduce((total, s) => total + s.unread, 0);
  return '$(organization) ' + sessions.length + '  $(mail) ' + unread + '  $(lock) ' + files.length;
};

exports.rows = ({ sessions, tasks, files }) => [
  ...sessions.map(s => ({ label: '$(person) ' + clean(s.name), description: s.unread + ' unread' })),
  ...tasks.map(t => ({
    label: '$(checklist) ' + clean(t.title),
    description: clean([t.priority, t.abandoned ? 'abandoned' : t.blocked_by.length ? 'blocked' : t.status, t.assignee].filter(Boolean).join(' · '))
  })),
  ...files.map(f => ({ label: '$(lock) ' + clean(f.file), description: clean(f.name) + ' · ' + f.seconds + 's' }))
];
