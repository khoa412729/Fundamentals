const assert = require('node:assert/strict');
const build = require('./emblem.cjs');

const motif = {id:'leaf', ink:'mixed', d:'M0 0 Q3 8 10 9 L10 0Z', instances:[[0,0,0,1,1],[0,0,0,-1,1]]};
const spec = {size:32, paint:{red:'#ff0000', teal:'#00ffee', mixed:[['red',1],['teal',2]]}, motifs:[motif]};
const {svg, palette} = build(spec);
assert.match(palette.mixed, /^#[0-9a-f]{6}$/i);
assert.equal(svg.match(/<path/g).length, 2);
assert.match(svg, /scale\(-1 1\)/);
for (const bad of [{id:'">x'}, {d:'M0 0" onload="x'}, {instances:[[0,0,0,1,0]]}, {ink:'other'}])
  assert.throws(()=>build({...spec, motifs:[{...motif,...bad}]}));
assert.throws(()=>build({...spec, motifs:[motif,motif]}));
assert.throws(()=>build({...spec, paint:{mixed:[['missing',1]]}}));
console.log('PASS spectral emblem and SVG attribute checks');
