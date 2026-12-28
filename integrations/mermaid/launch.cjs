// Use the installed CLI directly: upstream invokes npx through execFile,
// which cannot execute Windows .cmd shims and can download packages at runtime.
const childProcess = require('node:child_process');
const { syncBuiltinESMExports } = require('node:module');
const { join } = require('node:path');
const { pathToFileURL } = require('node:url');
const { existsSync } = require('node:fs');
// Reuse a locally installed browser rather than downloading Chromium at runtime.
if (!process.env.PUPPETEER_EXECUTABLE_PATH && process.platform === 'win32') {
  const candidates = [
    join(process.env.ProgramFiles || 'C:/Program Files', 'Google/Chrome/Application/chrome.exe'),
    join(process.env['ProgramFiles(x86)'] || 'C:/Program Files (x86)', 'Microsoft/Edge/Application/msedge.exe')
  ];
  const browser = candidates.find(existsSync);
  if (browser) process.env.PUPPETEER_EXECUTABLE_PATH = browser;
}
const originalExecFile = childProcess.execFile;
childProcess.execFile = function (file, args, ...rest) {
  if (file === 'npx' && args[0] === '--prefer-offline' && args[1] === '-y' &&
      args[2] === '@mermaid-js/mermaid-cli@11.4.2') {
    return originalExecFile(process.execPath, [
      join(__dirname, 'node_modules/@mermaid-js/mermaid-cli/src/cli.js'),
      '-p', join(__dirname, 'puppeteer.json'), ...args.slice(3)
    ], ...rest);
  }
  return originalExecFile(file, args, ...rest);
};
syncBuiltinESMExports();
import(pathToFileURL(join(__dirname, 'node_modules/@lioneltay/mermaid-mcp/dist/index.js')).href);
