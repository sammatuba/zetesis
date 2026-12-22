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
// Formatting would change or drop these characters: the field keeps showing them.
for (const text of ['**Result** is 2*3*4.', '- call __init__ first', '**Loss** is $x_1 + y_2$ per step', '- keep \\{braces\\}', '**See**\n\n[R1]: https://example.org/paper', '**When** a<b and c>d hold']) {
    assert.equal(hasMarkdown(text), false, text);
}
// The same characters inside code are shown as they are.
for (const text of ['Run `a*b*c` first.', '```\n__init__ and 2*3*4\n```', '**bold**text goes on', 'both *describe*, and *defend*.', '| a \\| b | c |\n| --- | --- |\n| 1 | 2 |']) {
    assert.equal(hasMarkdown(text), true, text);
}
// 10,000 characters of near-syntax answer at once. The first version needed minutes.
for (const text of ['[a](' .repeat(2500), '[a](x' + ' '.repeat(9990), '\n'.repeat(10000), '<https://a'.repeat(1000), '`'.repeat(9999) + 'x', '*a'.repeat(5000), '```\n'.repeat(2500), '$a'.repeat(5000), '|'.repeat(10000), '<a'.repeat(5000)]) {
    const started = performance.now();
    hasMarkdown(text); hasMarkdown('**b** ' + text); plainExcerpt(text, 2000);
    const took = performance.now() - started;
    assert.ok(took < 1500, `${JSON.stringify(text.slice(0, 12))}… took ${Math.round(took)} ms`);
}
for (const text of ['p < 0.05 and n > 30', 'Compare [R1] [R2] with [R3].', '2*3*4 and 5 * 3', 'call __init__ on snake_case names', 'x <y and z> w']) {
    assert.equal(plainExcerpt(text), text);
}
assert.equal(plainExcerpt('| a | b |\n| --- | --- |\n| 1 | 2 |'), 'a b 1 2');
assert.equal(plainExcerpt('- one\n- `two`<br>three\n\n> four'), 'one two three four');
assert.equal(plainExcerpt('# Title\n\nSome **bold** and [a link](https://example.org).'), 'Title Some bold and a link.');
assert.equal(plainExcerpt(null), '');
assert.equal(plainExcerpt('word '.repeat(200), 20), 'word word word word…');
assert.equal(projectName('  '), 'Untitled project');
assert.equal(projectName(null), 'Untitled project');
assert.equal(projectName('Kept'), 'Kept');
console.log('markdown text checks passed');
