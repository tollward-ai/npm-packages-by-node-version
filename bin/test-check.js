// node bin/test-check.js package-lock.json...  compares static/check.js with npm's own engine check (npm-install-checks)
const fs = require('fs'), path = require('path'), C = require('../static/check.js'), I = require(path.join(path.dirname(process.execPath), 'node_modules/npm/node_modules/npm-install-checks')); let bad = 0;
for (const f of process.argv.slice(2)) { const t = fs.readFileSync(f, 'utf8'), d = JSON.parse(t), r = C.read(t); for (const v of ['16.20.2', '18.20.8', '20.20.2', '22.12.0', '24.24.0', '26.15.1']) {
    const ours = C.refusing(r.list, v).map(p => p.name + '@' + p.version).sort(), theirs = new Set();
    for (const [k, p] of Object.entries(d.packages)) if (k && !p.link) { try { I.checkEngine({ ...p, engines: Array.isArray(p.engines) ? undefined : p.engines && { node: p.engines.node } }, undefined, v); } catch (e) { theirs.add((p.name || k.split('node_modules/').pop()) + '@' + p.version); } }
    const same = JSON.stringify(ours) === JSON.stringify([...theirs].sort()); bad += same ? 0 : 1; console.log(same ? 'same' : 'DIFFERENT', v, r.list.length, 'packages, refuse', ours.length, same ? ours.slice(0, 3).join(' ') : ours + ' / ' + [...theirs]); } }
process.exit(bad ? 1 : 0);
