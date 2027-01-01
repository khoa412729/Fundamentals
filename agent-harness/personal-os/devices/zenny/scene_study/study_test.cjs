const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {execFileSync} = require('node:child_process');
const dir = fs.mkdtempSync(path.join(require('node:os').tmpdir(),'dock-'));
const source = require('./dock.json');
for (const [name, offset] of [['base',0],['wide',35]]) {
  const spec = structuredClone(source);
  spec.parts.find(p=>p[0]==='clamp')[1] += offset;
  const file = path.join(dir,name+'.json');
  const out = path.join(dir,name);
  fs.writeFileSync(file,JSON.stringify(spec));
  execFileSync(process.execPath,[path.join(__dirname,'study.cjs'),file,out]);
  const scene = JSON.parse(fs.readFileSync(path.join(out,'scene.json')));
  const svg = fs.readFileSync(path.join(out,'actor.svg'),'utf8');
  assert.equal(scene.parts.length,source.parts.reduce((n,p)=>n+(p[7]?2:1),0));
  assert.equal(scene.palette[0].toLowerCase(),source.paint[0].toLowerCase());
  assert.equal(scene.palette[5].toLowerCase(),source.paint[1].toLowerCase());
  const [, , width] = svg.match(/viewBox="([^"]+)"/)[1].split(' ').map(Number);
  const right = scene.parts.find(p=>p.id==='clamp_R');
  assert.equal(right.x,81+offset);
  assert.ok(Math.abs((scene.anchors.contact[0]-.5)*width-right.x-right.w/2)<1e-6);
  assert.ok(scene.anchors.contact[1]<scene.anchors.foot[1]);
  for (const p of scene.parts) assert.ok(svg.includes('id="'+p.id+'"'));
}
console.log('Verified palette endpoints, SVG IDs and clamp contact at two widths.');
