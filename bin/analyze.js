// For each package: the newest release for every Node version, what the newest asks for, release lines, short rules for the checker. node bin/analyze.js
const fs = require('fs'), path = require('path'), N = require(path.join(path.dirname(process.execPath), 'node_modules/npm/node_modules/semver')), R = path.join(__dirname, '..');
const list = JSON.parse(fs.readFileSync(R + '/out/node.json', 'utf8')), NODES = {}; for (const m of ['14', '16', '18', '20', '22', '24', '26']) NODES[m] = list.find(x => x.version.startsWith('v' + m + '.')).version.slice(1);
const names = JSON.parse(fs.readFileSync(R + '/out/names.json', 'utf8')), facts = [], rules = {}, odd = [];
const fits = (v, r) => r === null || N.satisfies(v, r);   // a range npm can't read fits nothing, as in npm
for (const [i, name] of names.entries()) {
    const f = R + '/out/meta/' + name.replaceAll('/', '~') + '.json'; if (!fs.existsSync(f)) continue;
    const d = JSON.parse(fs.readFileSync(f, 'utf8')); if (!d.latest || !N.valid(d.latest)) continue;
    let vs = d.versions.filter(v => N.valid(v[0]) && !N.prerelease(v[0]) && N.lte(v[0], d.latest)).map(v => ({ v: v[0], node: v[1], date: v[2], old: v[3] })).sort((a, b) => N.rcompare(a.v, b.v));
    const live = vs.filter(v => !v.old || d.deprecated); if (!live.length) continue; const l = live[0]; if (l.node !== null && N.validRange(l.node) === null) odd.push([name, l.node]);
    const o = { name, rank: i + 1, desc: d.desc, type: d.type, deprecated: typeof d.deprecated === 'string' ? d.deprecated.slice(0, 300) : d.deprecated ? 'yes' : '', repo: d.repo, latest: l.v, date: l.date, node: l.node, for: {}, lines: [] };
    for (const [k, node] of Object.entries(NODES)) { const n = live.find(v => fits(node, v.node)) ?? vs.find(v => fits(node, v.node)); if (!n) { o.for[k] = null; continue; }
        // the oldest release that every later one agrees with in refusing this Node version
        let gone = null; for (const v of vs) { if (fits(node, v.node)) break; gone = v; }
        o.for[k] = { v: n.v, date: n.date, node: n.node, old: n.old ? 1 : 0, dropped: gone && n !== l ? [gone.v, gone.date, gone.node] : null }; }
    const seen = {}; for (const v of live) { const m = v.v.split('.')[0]; if (!seen[m]) o.lines.push(seen[m] = { v: v.v, date: v.date, node: v.node, on: Object.keys(NODES).filter(k => fits(NODES[k], v.node)) }); } o.lines = o.lines.slice(0, 8);
    facts.push(o);
    const r = []; for (const v of live) { const c = v.node ?? '*', last = r.at(-1); if (last && last[0] === c) last[2] = v.v; else r.push([c, v.v, v.v]); } rules[name] = r;
}
fs.writeFileSync(R + '/out/facts.json', JSON.stringify({ nodes: NODES, packages: facts })); fs.writeFileSync(R + '/out/rules.json', JSON.stringify(rules));
const say = facts.filter(f => f.node !== null), differ = facts.filter(f => new Set(Object.values(f.for).map(x => x?.v)).size > 1);
console.log(facts.length, 'packages,', say.length, 'state a Node version,', differ.length, 'differ between Node versions', NODES, 'unreadable', odd.slice(0, 5));
for (const k of Object.keys(NODES)) console.log('Node', k, 'newest refuses:', facts.filter(f => f.for[k]?.v !== f.latest).length, facts.filter(f => f.for[k]?.v !== f.latest).slice(0, 14).map(f => f.name + ' ' + f.latest + '→' + (f.for[k]?.v ?? '-')).join(', '));
