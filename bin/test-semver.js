// Compares static/semver.js with npm's own semver, for every "engines" range in the data. node bin/test-semver.js
const fs = require('fs'), path = require('path'), S = require('../static/semver.js'), N = require(path.join(path.dirname(process.execPath), 'node_modules/npm/node_modules/semver'));
const R = new Set(['>14', '<=14', '<14', '>=14', '=14', '14', 'v14', '^14 || ^16', '14 - 16', '14.2 - 16.3.1', '~14.2', '~14', '^0.12', '^0.0.3', '>=14.0.0-rc.1', '*', '', 'x', '>= 14 < 18', '>=14.x', '14.x || >=16', '>=14 , <18', 'node', '>=6.*', '= 14.21.3', '>= v12', '^14.21.3 || >16', '<18.0.0-0', '>*', '^14 || foo', 'foo || ^14', '>=14 ||']);
const meta = path.join(__dirname, '../out/meta'); for (const f of fs.readdirSync(meta)) for (const v of JSON.parse(fs.readFileSync(path.join(meta, f), 'utf8')).versions) if (v[1] !== null) R.add(v[1]);
const V = ['0.10.48', '0.12.18', '4.9.1', '6.17.1', '8.17.0', '10.24.1', '12.22.12', '14.0.0', '14.21.3', '15.14.0', '16.20.2', '17.9.1', '18.20.8', '19.9.0', '20.9.0', '20.20.2', '22.12.0', '22.13.0', '24.0.0', '24.9.0', '25.9.0', '26.13.0', '27.0.0'];
let n = 0, bad = 0, unread = 0;
for (const r of R) { const valid = N.validRange(r) !== null; if (!valid) unread++; for (const v of V) { n++; const want = valid ? N.satisfies(v, r) : null, got = S.satisfies(v, r); if (want !== got && ++bad < 30) console.log('WRONG', JSON.stringify(r), v, 'npm', want, 'ours', got); } }
console.log(R.size + ' ranges (' + unread + " npm can't read), " + n + ' answers, ' + bad + ' wrong'); process.exit(bad ? 1 : 0);
