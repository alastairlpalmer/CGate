// Join the scripts every page loads into one file (static/js/app.bundle.js),
// in the order of static/js/bundle.txt. They were each loaded with `defer`,
// which runs them in document order after the page is read; one deferred
// file with the same code in the same order runs the same way, with one
// request instead of one each (pre-launch review).
//
// esbuild makes each script smaller first: it takes out the comments and the
// spaces, and gives the names inside a function one letter. A phone then
// downloads about half as much. Each script is made smaller by itself, so
// they still do not share names. A *.min.js file is small already and goes
// in as it is.
//
// The second line of the file holds two SHA-256 values: of the scripts that
// it was made from, and of the code after that line. With them,
// core/tests/test_phone_speed.py finds a bundle that is out of date or that
// a person changed by hand, and it does not need Node.
//
// Run: npm run build:js   (from horse_management/). Commit the result.
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync } from 'node:fs';
import { transformSync } from 'esbuild';

const root = new URL('../static/', import.meta.url);
const list = readFileSync(new URL('js/bundle.txt', root), 'utf8')
    .split('\n').map((line) => line.trim())
    .filter((line) => line && !line.startsWith('#'));

const sha256 = (text) => createHash('sha256').update(text, 'utf8').digest('hex');

// es2020: the newest syntax that the scripts use themselves, so an older
// phone that runs them today also runs the smaller file.
const smaller = (path, code) => (
    path.endsWith('.min.js') ? code : transformSync(code, { minify: true, target: 'es2020', sourcefile: path }).code
);

const sources = [];
const parts = [];
for (const path of list) {
    const code = readFileSync(new URL(path, root), 'utf8');
    sources.push(`${path}\n${code}\n`);
    // A ';' and a new line between files: a file that ends without one
    // must not run into the next.
    parts.push(`/* ── ${path} ── */\n${smaller(path, code).trimEnd()}\n;\n`);
}
const code = parts.join('');
writeFileSync(
    new URL('js/app.bundle.js', root),
    '/* Built by tools/build_js.mjs from static/js/bundle.txt. Do not edit. */\n' +
    `/* sources ${sha256(sources.join(''))} code ${sha256(code)} */\n${code}`,
);
console.log(`js/app.bundle.js: ${list.length} files, ${Buffer.byteLength(code)} bytes`);
