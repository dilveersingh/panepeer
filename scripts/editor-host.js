// Run using VS Code's --extensionTestsPath in an isolated profile.
const assert = require('node:assert/strict');
const vscode = require('vscode');
exports.run = async () => {
  const extension = vscode.extensions.getExtension('panepeer-contributors.panepeer');
  assert.ok(extension, 'PanePeer extension must be installed');
  await extension.activate();
  assert.ok(extension.isActive);
  const commands = await vscode.commands.getCommands(true);
  assert.ok(commands.includes('panepeer.show'));
  const data = await vscode.commands.executeCommand('panepeer.refresh');
  assert.ok(Array.isArray(data.sessions));
  assert.ok(Array.isArray(data.files));
  assert.ok(Array.isArray(data.tasks));
  console.log('PanePeer extension host and CLI snapshot passed');
};
