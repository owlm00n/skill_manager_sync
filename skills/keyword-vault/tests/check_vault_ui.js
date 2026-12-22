const fs = require('fs');
const path = require('path');
const vm = require('vm');
const assert = require('assert');

const html = fs.readFileSync(path.join(__dirname, '..', 'web', 'vault.html'), 'utf8');

function extract(startMarker, endMarker) {
  const start = html.indexOf(startMarker);
  const end = html.indexOf(endMarker, start);
  assert(start >= 0 && end > start, `Cannot extract ${startMarker}`);
  return html.slice(start, end).trim();
}

const buildCopyText = vm.runInNewContext(`(${extract('function buildCopyText', 'async function copyText')})`);
const detectLevel = vm.runInNewContext(`(${extract('function detectLevel', 'function loadLogText')})`);

assert.strictEqual(buildCopyText(['timeout', 'No Response'], 'regex_or'), 'timeout|(?:No Response)');
assert.strictEqual(buildCopyText(['No Response'], 'space'), '"No Response"');
assert.strictEqual(buildCopyText(['No Response'], 'regex_wild'), '.*No\\s+Response.*');
assert.strictEqual(buildCopyText(["it's"], 'grep_or'), "grep -E 'it'\\''s'");
assert.strictEqual(buildCopyText(['a', 'b'], 'prompt'), 'a\n\nb');
assert.strictEqual(buildCopyText([], 'regex_or'), '');

assert.strictEqual(detectLevel('ERROR WARN [TX]'), 'ERROR');
assert.strictEqual(detectLevel('WARNING [RX]'), 'WARN');
assert.strictEqual(detectLevel('[TX] [RX] INFO'), 'TX');
assert.strictEqual(detectLevel('[RX] INFO'), 'RX');
assert.strictEqual(detectLevel('INFO'), 'INFO');
assert.strictEqual(detectLevel('plain'), 'OTHER');

assert(html.includes('/api/vault/'), 'UI must use unified API routes');
assert(html.includes('execCommand'), 'clipboard fallback must remain available');
assert(!html.includes('Access-Control-Allow-Origin'), 'UI must not depend on wildcard CORS');

console.log('vault UI checks passed');
