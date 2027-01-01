// Named SVG motifs, editable paths, spectral mixtures and per-instance placement.
const fs = require('node:fs');
const path = require('node:path');
const spectral = require('spectral.js');

function build({size, paint, motifs}) {
  if (!Number.isFinite(size) || size <= 0 || !Array.isArray(motifs) || !motifs.length)
    throw Error('Give the square artboard size and a nonempty motif list');
  const palette = new Map();
  const ids = new Set();
  for (const [name, recipe] of Object.entries(paint)) {
    let color = recipe;
    if (Array.isArray(recipe)) {
      const parts = recipe.map(([ink, weight]) => {
        if (!palette.has(ink) || !Number.isFinite(weight) || weight <= 0)
          throw Error('Use positive weights of previously named pigments');
        return [new spectral.Color(palette.get(ink)), weight];
      });
      if (!parts.length) throw Error('Empty pigment recipe');
      color = spectral.mix(...parts).toString();
    }
    if (typeof color !== 'string' || !/^#[0-9a-f]{6}$/i.test(color)) throw Error('Use #rrggbb pigments');
    palette.set(name, color);
  }
  const layers = motifs.map(({id, ink, d, instances = [[0,0,0,1,1]]}) => {
    if (typeof id !== 'string' || !/^[a-z][a-z0-9_-]*$/i.test(id) || ids.has(id) ||
        !palette.has(ink) || typeof d !== 'string' || !/^[Mm][MmLlHhVvCcSsQqTtAaZz0-9eE., +\-]*$/.test(d)
        || !Array.isArray(instances) || !instances.length)
      throw Error('Check unique motif names, ink, path data and placements');
    ids.add(id);
    const shapes = instances.map(instance => {
      if (!Array.isArray(instance) || instance.length !== 5 || !instance.every(Number.isFinite)
          || !instance[3] || !instance[4]) throw Error('Expected [x,y,angle,scaleX,scaleY]');
      const [x,y,a,sx,sy] = instance;
      return `<path transform="translate(${x} ${y}) rotate(${a}) scale(${sx} ${sy})" d="${d}"/>`;
    });
    return `<g id="${id}" inkscape:groupmode="layer" inkscape:label="${id}" fill="${palette.get(ink)}">${shapes.join('\n')}</g>`;
  });
  return {palette: Object.fromEntries(palette), svg:
    `<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" viewBox="${-size/2} ${-size/2} ${size} ${size}" width="${size}" height="${size}" fill-rule="evenodd">\n${layers.join('\n')}\n</svg>`};
}

if (require.main === module) {
  const [source, out] = process.argv.slice(2);
  const {svg, palette} = build(JSON.parse(fs.readFileSync(source, 'utf8')));
  fs.mkdirSync(out);
  fs.writeFileSync(path.join(out, 'emblem.svg'), svg, {flag:'wx'});
  fs.writeFileSync(path.join(out, 'palette.json'), JSON.stringify(palette, null, 2), {flag:'wx'});
}
module.exports = build;
