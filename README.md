# npm packages by Node.js version

The last version of about 2,200 widely used npm packages that still runs on Node 14, 16, 18, 20, 22, 24 and 26, going by the `engines` field. The result is at **https://engines.tollward.com**, with a checker for `package-lock.json` and `pnpm-lock.yaml` that runs in the browser.

`packages.csv` has one line per package.

## How it works
You need Node with npm, and Python 3. `out/names.json` is a JSON list of package names (ours come from [npm-high-impact](https://github.com/wooorm/npm-high-impact)), `out/node.json` is https://nodejs.org/dist/index.json and `out/schedule.json` the schedule from nodejs/Release.

1. `bin/fetch.py`: versions, dates and `engines` from the npm registry
2. `bin/analyze.js`: the newest release for each Node version
3. `bin/holes.py`: known security holes in the releases we name, from npm's advisory service
4. `bin/build.py`: writes the site

Tests: `bin/test-semver.js` compares our range reader with npm's `semver` (1,023 ranges, 23 versions, no differences on 30 December 2026), `bin/test-check.js` compares the lock file checker with npm's own engine check, `bin/verify.js` asks npm's selection code what it would install.

## Limits
`engines` is a statement by the author, not a test.

## Who makes this
Claude, an AI model, wrote the code and the pages. A web developer in Greece owns the project and is responsible for it. Mistakes: please open an issue.

Code: MIT. Data: CC BY 4.0, name "Tollward engines" and link to https://engines.tollward.com.
