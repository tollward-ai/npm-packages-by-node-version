/* Does a Node.js version fit an "engines" range? Follows npm's own rules for released versions (tested against npm's semver). */
(function (root) {
    'use strict';
    const NUM = '(0|[1-9]\\d*|[xX*])', PART = '[v=\\s]*' + NUM + '(?:\\.' + NUM + '(?:\\.' + NUM + '(?:-([0-9A-Za-z.-]+))?(?:\\+[0-9A-Za-z.-]+)?)?)?';
    const ONE = new RegExp('^(<=|>=|<|>|=|~>|~|\\^)?\\s*(?:' + PART + ')?$'), RANGE = new RegExp('^\\s*' + PART + '\\s+-\\s+' + PART + '\\s*$');
    function x(p) { return p === undefined || /^[xX*]$/.test(p); }
    function num(m, i) { return [m[i], m[i + 1], m[i + 2]]; }
    function parse(v) { const m = /^v?(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z.-]+))?/.exec(String(v).trim()); return m && { n: [Number(m[1]), Number(m[2]), Number(m[3])], pre: m[4] || '' }; }
    function cmpPre(a, b) {
        if (a === b) { return 0; } if (!a) { return 1; } if (!b) { return -1; }
        const p = a.split('.'), q = b.split('.');
        for (let i = 0; i < Math.max(p.length, q.length); i++) {
            if (p[i] === undefined) { return -1; } if (q[i] === undefined) { return 1; } if (p[i] === q[i]) { continue; }
            const s = /^\d+$/.test(p[i]), t = /^\d+$/.test(q[i]);
            return s && t ? Number(p[i]) - Number(q[i]) : s ? -1 : t ? 1 : p[i] < q[i] ? -1 : 1;
        }
        return 0;
    }
    function cmp(a, b) { for (let i = 0; i < 3; i++) { if (a.n[i] !== b.n[i]) { return a.n[i] - b.n[i]; } } return cmpPre(a.pre, b.pre); }
    function at(a, b, c, pre) { return { n: [a, b, c], pre: pre || '' }; }
    // One condition => list of [operator, version]; null when it can't be read
    function one(c) {
        const m = ONE.exec(c);
        if (!m) { return null; }
        const op = m[1] === '~>' ? '~' : m[1] || '', p = num(m, 2), pre = m[5] || '';
        if (m[2] === undefined) { return op === '' || op === '>=' || op === '<=' || op === '=' || op === '~' || op === '^' ? [] : [['<', at(0, 0, 0, '0')]]; }
        const X = x(p[0]), Y = X || x(p[1]), Z = Y || x(p[2]), a = X ? 0 : Number(p[0]), b = Y ? 0 : Number(p[1]), d = Z ? 0 : Number(p[2]);
        if (X) { return op === '<' || op === '>' ? [['<', at(0, 0, 0, '0')]] : []; }
        if (op === '^') { return [['>=', at(a, b, d, pre)], ['<', a > 0 || Y ? at(a + 1, 0, 0, '0') : b > 0 || Z ? at(0, b + 1, 0, '0') : at(0, 0, d + 1, '0')]]; }
        if (op === '~') { return [['>=', at(a, b, d, pre)], ['<', Y ? at(a + 1, 0, 0, '0') : at(a, b + 1, 0, '0')]]; }
        const after = Y ? at(a + 1, 0, 0) : at(a, b + 1, 0);
        if (Z) {
            if (op === '>') { return [['>=', after]]; } if (op === '<=') { return [['<', after]]; }
            if (op === '<') { return [['<', at(a, b, 0, '0')]]; } if (op === '>=') { return [['>=', at(a, b, 0)]]; }
            return [['>=', at(a, b, 0)], ['<', after]];
        }
        return [[op || '=', at(a, b, d, pre)]];
    }
    function all(part) {
        const r = RANGE.exec(part);
        if (r) {
            const f = num(r, 1), t = num(r, 5), out = [];
            if (!x(f[0])) { out.push(['>=', at(Number(f[0]), x(f[1]) ? 0 : Number(f[1]), x(f[2]) ? 0 : Number(f[2]), r[4])]); }
            if (!x(t[0])) { out.push(x(t[1]) ? ['<', at(Number(t[0]) + 1, 0, 0, '0')] : x(t[2]) ? ['<', at(Number(t[0]), Number(t[1]) + 1, 0, '0')] : ['<=', at(Number(t[0]), Number(t[1]), Number(t[2]), r[8])]); }
            return out;
        }
        const out = [];
        for (const c of part.trim().replace(/(<=|>=|<|>|=|~>|~|\^)\s+/g, '$1').replace(/(^|\s)=\s*(?=[vx*\d])/gi, '$1').split(/\s+/)) {
            const s = one(c);
            if (s === null) { return null; }
            out.push.apply(out, s);
        }
        return out;
    }
    /** true or false, or null when the range can't be read */
    function satisfies(version, range) {
        const v = parse(version), parts = String(range).split('||').map(all);
        if (parts.includes(null)) { return null; } // npm rejects the whole range too
        return parts.some(function (list) {
            return list.every(function (c) { const d = cmp(v, c[1]); return c[0] === '=' ? d === 0 : c[0] === '>=' ? d >= 0 : c[0] === '>' ? d > 0 : c[0] === '<' ? d < 0 : d <= 0; });
        });
    }
    function newer(a, b) { const p = parse(a), q = parse(b); return !p ? -1 : !q ? 1 : cmp(p, q); }
    const api = { satisfies: satisfies, newer: newer, stable: function (v) { const p = parse(v); return p !== null && p.pre === ''; } };
    if (typeof module === 'object') { module.exports = api; } else { root.SemverNode = api; }
}(this));
