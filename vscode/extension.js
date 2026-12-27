'use strict';
const { execFile } = require('node:child_process');
const path = require('node:path');
const { summarize, rows } = require('./view');

exports.activate = function (context) {
  const vscode = require('vscode');
  const bar = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Left, 20);
  bar.command = 'panepeer.show';
  bar.tooltip = 'PanePeer • Show local board';
  let timer, pending, disposed = false;

  function load() {
    if (pending) return pending;
    const config = vscode.workspace.getConfiguration('panepeer');
    const exe = config.get('executable', 'panepeer');
    if (exe !== 'panepeer' && !path.isAbsolute(exe)) {
      return Promise.reject(new Error('Set an absolute path in panepeer.executable'));
    }
    pending = new Promise((resolve, reject) => {
      execFile(exe, ['dashboard', '--json'], {
        cwd: context.extensionPath, windowsHide: true, timeout: 8000,
        shell: false, maxBuffer: 4194304
      }, (err, stdout) => {
        if (err) return reject(new Error('Check your local PanePeer install and panepeer.executable setting.'));
        try { resolve(JSON.parse(stdout)); }
        catch { reject(new Error('Unexpected CLI output. Check your PanePeer version.')); }
      });
    }).finally(() => { pending = undefined; });
    return pending;
  }

  async function refresh(show = false) {
    try {
      const data = await load();
      if (disposed) return;
      bar.text = summarize(data);
      if (show) await vscode.window.showQuickPick(rows(data), {
        title: 'PanePeer • Local board (untrusted peer text)',
        placeHolder: 'Filter sessions, tasks and file reservations',
        matchOnDescription: true
      });
      return data;
    } catch (error) {
      if (disposed) return;
      bar.text = '$(warning) PanePeer';
      if (show) vscode.window.showWarningMessage(error.message);
    }
  }

  function restart() {
    clearInterval(timer);
    const delay = vscode.workspace.getConfiguration('panepeer').get('pollSeconds', 15);
    timer = setInterval(() => refresh(), Math.max(5, delay) * 1000);
    refresh();
  }
  context.subscriptions.push(bar,
    vscode.commands.registerCommand('panepeer.show', () => refresh(true)),
    vscode.commands.registerCommand('panepeer.refresh', () => refresh()),
    vscode.workspace.onDidChangeConfiguration(e => { if (e.affectsConfiguration('panepeer')) restart(); }),
    { dispose() { disposed = true; clearInterval(timer); } });
  bar.show();
  restart();
};
