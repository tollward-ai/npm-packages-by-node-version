/* Reads package-lock.json, npm-shrinkwrap.json or pnpm-lock.yaml in the browser and lists what refuses a Node.js version. Nothing is uploaded. */
(function (root) {
    'use strict';
    const S = typeof module === 'object' ? require('./semver.js') : root.SemverNode;
    /** => {own: range or null, list: [{name, version, node, dev}], error} */
    function read(text) {
        const list = [], seen = new Set();
        function add(name, version, node, dev, optional) { const k = name + '@' + version; if (!seen.has(k)) { seen.add(k); list.push({ name: name, version: version, node: typeof node === 'string' ? node : null, dev: !!dev, optional: !!optional }); } }
        if (/^\s*lockfileVersion:/m.test(text) && !/^\s*\{/.test(text)) {
            const at = text.search(/^packages:\s*$/m), part = at < 0 ? '' : text.slice(at).split(/\n(?=[a-z]\w*:)/)[0].replace(/\r/g, '');
            part.split(/\n(?= {2}\S)/).slice(1).forEach(function (b) {
                const m = /^ {2}'?\/?((?:@[^/@\s]+\/)?[^@/\s']+)[@/]([^:('\s]+)/.exec(b);
                const e = /^\s+engines:\s*\{[^}]*?\bnode:\s*(?:'([^']*)'|"([^"]*)"|([^,}]+))/m.exec(b);
                if (m) { add(m[1], m[2], e ? (e[1] || e[2] || e[3]).trim() : null, /^\s+dev: true/m.test(b)); }
            });
            return { own: null, list: list, error: list.length ? '' : 'No packages found in this pnpm-lock.yaml.' };
        }
        if (/^# yarn lockfile/m.test(text) || /^__metadata:/m.test(text)) { return { own: null, list: list, error: 'yarn.lock doesn’t say which Node versions the packages need. Use package-lock.json or pnpm-lock.yaml, or look up single packages below.' }; }
        let d;
        try { d = JSON.parse(text); } catch (e) { return { own: null, list: list, error: 'This can’t be read as package-lock.json or pnpm-lock.yaml. Is it the whole file?' }; }
        if (!d.packages) { return { own: null, list: list, error: d.dependencies && d.lockfileVersion === 1 ? 'This lock file is from npm 6 or older and doesn’t list what the packages need. Run “npm install --package-lock-only” with a newer npm first.' : 'This looks like another file. The checker needs package-lock.json, not package.json.' }; }
        Object.keys(d.packages).forEach(function (p) {
            const x = d.packages[p], i = p.lastIndexOf('node_modules/');
            if (i >= 0 && !x.link && x.version) { const e = x.engines; add(x.name || p.slice(i + 13), x.version, Array.isArray(e) ? (e.find(function (s) { return /^node/.test(s); }) || '').slice(4).trim() || null : e && e.node, x.dev || x.devOptional, x.optional || x.devOptional); }
        });
        const me = d.packages[''] || {};
        return { own: (me.engines && me.engines.node) || null, list: list, error: '' };
    }
    function refusing(list, node) { return list.filter(function (p) { return p.node !== null && S.satisfies(node, p.node) !== true; }); }
    /** Nearest newer and nearest older release that fits. rules: [range, newest, oldest], newest first. */
    function near(rules, installed, node) {
        let up = null, down = null;
        for (let i = rules.length - 1; i >= 0 && !up; i--) { if (S.newer(rules[i][2], installed) > 0 && S.satisfies(node, rules[i][0])) { up = rules[i][2]; } }
        for (let i = 0; i < rules.length && !down; i++) { if (S.newer(rules[i][1], installed) < 0 && S.satisfies(node, rules[i][0])) { down = rules[i][1]; } }
        return { up: up, down: down };
    }
    function rulesOf(d) {
        const latest = d['dist-tags'].latest, out = [];
        Object.keys(d.versions).filter(function (v) { return S.stable(v) && S.newer(v, latest) <= 0; }).sort(function (a, b) { return S.newer(b, a); }).forEach(function (v) {
            const e = d.versions[v].engines, c = (e && typeof e.node === 'string' && e.node) || '*', last = out[out.length - 1];
            if (last && last[0] === c) { last[2] = v; } else { out.push([c, v, v]); }
        });
        return out;
    }
    if (typeof module === 'object') { module.exports = { read: read, refusing: refusing, near: near }; return; }

    const area = document.getElementById('lock'), file = document.getElementById('file'), pick = document.getElementById('node'), out = document.getElementById('result');
    let rules = null;
    function el(tag, text, cls) { const n = document.createElement(tag); if (text !== undefined) { n.textContent = text; } if (cls) { n.className = cls; } return n; }
    function many(n, w) { return n.toLocaleString('en-US') + ' ' + w + (n === 1 ? '' : 's'); }
    async function run() {
        const text = area.value;
        out.replaceChildren();
        if (!text.trim()) { return; }
        const r = read(text);
        if (r.error) { out.append(el('p', r.error, 'fail')); return; }
        if (rules === null) { try { rules = await (await fetch('/data/rules.json')).json(); } catch (e) { rules = {}; } }
        show(r);
    }
    function show(r) {
        const node = pick.value, major = node.split('.')[0], all = refusing(r.list, node), bad = all.filter(function (p) { return !p.optional; }), skipped = all.length - bad.length, names = new Set(bad.map(function (p) { return p.name; }));
        out.replaceChildren();
        out.append(el('h3', bad.length === 0 ? 'None of your ' + many(r.list.length, 'package') + ' refuses Node.js ' + major : many(bad.length, 'package') + ' of ' + r.list.length.toLocaleString('en-US') + (bad.length === 1 ? ' refuses' : ' refuse') + ' Node.js ' + major));
        if (r.own && S.satisfies(node, r.own) !== true) { out.append(el('p', 'Your own package.json asks for Node ' + r.own + ', so it refuses it too.', 'warn')); }
        if (skipped) { out.append(el('p', 'Not counted: ' + many(skipped, 'optional package') + ', mostly for other operating systems. npm skips those when they don’t fit.', 'soft')); }
        if (bad.length === 0) { out.append(el('p', 'At least none says so: many packages don’t state a version. Run your tests before you switch.')); return; }
        const box = el('div', undefined, 'scroll'), t = el('table'), h = el('tr'), b = el('tbody');
        ['Package', 'Installed', 'It asks for', 'First newer release that fits', 'Last older release that fits'].forEach(function (x) { const th = el('th', x); th.scope = 'col'; h.append(th); });
        t.append(el('thead')); t.tHead.append(h); t.append(b);
        bad.slice(0, 300).forEach(function (p) {
            const tr = el('tr'), th = el('th'), a = el('a', p.name), c = el('td'), n = rules[p.name] ? near(rules[p.name], p.version, node) : null;
            a.href = rules[p.name] ? '/' + p.name + '/' : 'https://www.npmjs.com/package/' + p.name; th.scope = 'row'; th.append(a); if (p.dev) { th.append(el('small', ' (dev)')); }
            c.append(el('code', 'node ' + p.node));
            tr.append(th, el('td', p.version), c, el('td', n ? n.up || '–' : 'Not in our list', n && n.up ? 'clean' : 'soft'), el('td', n ? n.down || '–' : '', n && n.down ? '' : 'soft')); b.append(tr);
        });
        box.append(t); out.append(box);
        if (bad.length > 300) { out.append(el('p', 'And ' + many(bad.length - 300, 'more package') + '.', 'soft')); }
        const unknown = Array.from(names).filter(function (n) { return !rules[n]; });
        if (unknown.length) {
            const btn = el('button', 'Look up ' + many(unknown.length, 'package') + ' at npm'); btn.type = 'button';
            btn.addEventListener('click', async function () {
                btn.disabled = true; let i = 0, miss = 0;
                for (const n of unknown) { btn.textContent = 'Looking… ' + (++i) + ' of ' + unknown.length; try { const res = await fetch('https://registry.npmjs.org/' + n.replace('/', '%2F'), { headers: { Accept: 'application/vnd.npm.install-v1+json' } }); if (res.ok) { rules[n] = rulesOf(await res.json()); } else { miss++; } } catch (e) { miss++; } }
                show(r); if (miss) { out.append(el('p', many(miss, 'package') + ' couldn’t be found at npm, so probably private.', 'soft')); }
            });
            out.append(el('p', 'We know about 2,000 widely used packages. For the others your browser can ask npm’s registry, which then sees their names.', 'soft'), btn);
        }
        out.append(el('p', 'A package that isn’t in your own package.json came in with another one. “npm explain NAME” shows which: update or pin that one.'));
    }
    area.addEventListener('input', run); pick.addEventListener('change', run);
    file.addEventListener('change', async function () { if (file.files[0]) { area.value = await file.files[0].text(); run(); } });
    area.addEventListener('dragover', function (e) { e.preventDefault(); });
    area.addEventListener('drop', async function (e) { const f = e.dataTransfer.files[0]; if (f) { e.preventDefault(); area.value = await f.text(); run(); } });
}(this));
