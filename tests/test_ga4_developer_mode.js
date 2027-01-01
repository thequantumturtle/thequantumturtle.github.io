const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const template = fs.readFileSync(path.join(__dirname, '../_includes/analytics-providers/google-analytics-4.html'), 'utf8');
const inline = template.match(/<script>([\s\S]*?)<\/script>/)[1];
const storageKey = 'qt.analytics.developer';
function storage(initial) {
  const map = new Map(initial === undefined ? [] : [[storageKey, initial]]);
  return {
    getItem: key => map.get(key) ?? null,
    setItem: (key, value) => map.set(key, value),
    removeItem: key => map.delete(key)
  };
}
function config(search = '', sessionStorage = storage(), hostname = 'thequantumturtle.github.io') {
  const context = { URLSearchParams, location: { search, hostname }, sessionStorage };
  context.window = context;
  vm.runInNewContext(inline, context);
  return Array.from(context.dataLayer[1]);
}
function debug(args) {
  return args.length === 3 && args[2].debug_mode === true;
}

test('ordinary visitors and campaign links preserve the existing config', () => {
  const session = storage();
  for (const query of ['', '?utm_source=linkedin&utm_medium=social&utm_campaign=chsh_v1_launch', '?qt_dev=invalid']) {
    assert.equal(config(query, session).length, 2);
    assert.equal(session.getItem(storageKey), null);
  }
});
test('explicit opt-in persists across navigation within the same tab', () => {
  const session = storage();
  assert.equal(debug(config('?qt_dev=1', session)), true);
  assert.equal(debug(config('', session)), true);
  assert.equal(session.getItem(storageKey), '1');
  assert.equal(debug(config('', storage())), false);
});
test('explicit opt-out clears the marker and omits debug_mode entirely', () => {
  const session = storage('1');
  assert.equal(config('?qt_dev=0', session).length, 2);
  assert.equal(session.getItem(storageKey), null);
  assert.equal(config('', session).length, 2);
});
test('explicit opt-in still works when session storage is blocked', () => {
  const blocked = new Proxy({}, { get() { throw Error('storage blocked'); } });
  assert.equal(debug(config('?qt_dev=1', blocked)), true);
  assert.equal(config('', blocked).length, 2);
  assert.equal(config('?qt_dev=0', blocked).length, 2);
});
test('loopback previews are debug traffic even without a flag', () => {
  for (const host of ['localhost', '127.0.0.1', '[::1]']) {
    assert.equal(debug(config('', storage(), host)), true);
  }
});
