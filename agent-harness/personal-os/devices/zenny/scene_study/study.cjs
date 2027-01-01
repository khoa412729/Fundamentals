// Each part: id, center x/y, width, height, depth, paint index, mirror.
const fs = require('node:fs'), path = require('node:path'), s = require('spectral.js');
const [source, out] = process.argv.slice(2);
const spec = JSON.parse(fs.readFileSync(source, 'utf8'));
const [cold, warm] = spec.paint.map(c => new s.Color(c));
const palette = [0,.15,.4,.65,.9,1].map(t => s.mix([cold,1-t],[warm,t]).toString());
palette.push(spec.signal);
const parts = spec.parts.flatMap(([id,x,y,w,h,d,i,pair]) =>
  (pair ? [-1,1] : [1]).map(sign => ({
    id: id + (pair ? (sign < 0 ? '_L' : '_R') : ''),
    x:x*sign,y,w,h,d,color:palette[i]
  })));
if (new Set(parts.map(p=>p.id)).size !== parts.length ||
    parts.some(p=> !/^[A-Za-z_][\w.-]*$/.test(p.id) ||
      ![p.x,p.y,p.w,p.h,p.d].every(Number.isFinite) ||
      Math.min(p.w,p.h,p.d)<=0 || !/^#[0-9a-f]{6}$/i.test(p.color)))
  throw Error('Check unique SVG names, dimensions and paint indices');
const left = Math.min(...parts.map(p=>p.x-p.w/2))-6;
const top = Math.min(...parts.map(p=>p.y-p.h/2))-6;
const width = Math.max(...parts.map(p=>p.x+p.w/2))-left+6;
const height = Math.max(...parts.map(p=>p.y+p.h/2))-top+6;
fs.mkdirSync(out,{recursive:true});
function save(name, data) { fs.writeFileSync(path.join(out,name),data,{flag:'wx'}); }
// Export normalized anchors in SVG coordinates for camera-independent staging.
const anchors = {};
for (const [key, [id, ax, ay]] of Object.entries(spec.anchors || {})) {
  const p = parts.find(part => part.id === id);
  if (!p || ![ax,ay].every(Number.isFinite)) throw Error('Invalid anchor: '+key);
  anchors[key] = [(p.x + (ax-.5)*p.w-left)/width, (p.y + (ay-.5)*p.h-top)/height];
}
save('scene.json',JSON.stringify({intent:spec.intent,palette,parts,anchors},null,2));
for (const plain of [true,false]) {
  const shapes = parts.map(({id,x,y,w,h,color}) =>
    `<rect id="${id}" x="${x-w/2}" y="${y-h/2}" width="${w}" height="${h}" rx="${Math.min(w,h)*.16}" fill="${plain?'#101824':color}"/>`);
  save(plain?'silhouette.svg':'actor.svg',
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${left} ${top} ${width} ${height}" width="${width}" height="${height}">\n${shapes.join('\n')}\n</svg>`);
}
