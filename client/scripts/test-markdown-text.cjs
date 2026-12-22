const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const Module = require('node:module');
const ts = require('typescript');
const file = path.join(__dirname, '../src/lib/markdown-text.ts');
const loaded = new Module(file, module);
loaded.filename = file; loaded.paths = module.paths;
loaded._compile(ts.transpileModule(fs.readFileSync(file, 'utf8'), { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022, esModuleInterop: true } }).outputText, file);
const { hasMarkdown, plainExcerpt, projectName } = loaded.exports;

for (const text of ['| a | b |\n| --- | --- |\n| 1 | 2 |', '## Heading', '- one\n- two', '1. first', '> quoted', 'Run `make`.', '**bold** start', 'an *italic* word', 'see [paper](https://example.org)', '<https://example.org>']) {
    assert.equal(hasMarkdown(text), true, text);
}
// Prose that only looks like syntax stays an ordinary field.
for (const text of ['', 'Plain prose.', 'Accuracy fell by 5 * 3 = 15 points, or 2*3*4.', 'p < 0.05 and n > 30', 'snake_case and __init__ names', 'Cited in [12] and [R3].', 'A cost of $5 - $10.', 'The A | B split', '#hashtag', '2026-12-22 was a Tuesday.', 'a*b and c*d']) {
    assert.equal(hasMarkdown(text), false, text);
}
assert.equal(plainExcerpt('# Title\n\nSome **bold** and [a link](https://example.org).'), 'Title Some bold and a link.');
assert.equal(plainExcerpt(null), '');
assert.equal(plainExcerpt('word '.repeat(200), 20), 'word word word word…');
assert.equal(projectName('  '), 'Untitled project');
assert.equal(projectName(null), 'Untitled project');
assert.equal(projectName('Kept'), 'Kept');
console.log('markdown text checks passed');
