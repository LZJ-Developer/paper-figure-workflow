// Native-object companion to draw_dual_output.py, not an SVG/Matplotlib importer.
import fs from 'node:fs/promises';
import path from 'node:path';
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';

const [scenePath, outputPath] = process.argv.slice(2);
if (!scenePath || !outputPath) throw new Error('Usage: node render_native_ppt.mjs scene.json figure.pptx');
const moduleRoot = process.env.PAPER_FIGURE_NODE_MODULES;
const resolver = moduleRoot ? createRequire(path.join(path.resolve(moduleRoot), '_figure_resolver.cjs')) : createRequire(import.meta.url);
const { Presentation, PresentationFile } = await import(pathToFileURL(resolver.resolve('@oai/artifact-tool')).href);
const scene = JSON.parse(await fs.readFile(scenePath, 'utf8'));
const presentation = Presentation.create({ slideSize: { width: scene.width, height: scene.height } });
const slide = presentation.slides.add();
slide.background.fill = '#FFFFFF';
for (const item of scene.elements) {
  if (item.kind === 'text') {
    const [left, top, width, height] = item.box;
    const shape = slide.shapes.add({geometry: 'textbox', name: item.name,
      position: {left, top, width, height, rotation: item.rotation},
      fill: 'none', line: {fill: 'none', width: 0}});
    shape.text = item.text;
    shape.text.style = {fontSize: `${item.font_pt}pt`, typeface: scene.font,
      color: item.color, alignment: 'center', verticalAlignment: 'middle',
      autoFit: 'none', wrap: 'none', insets: 0};
  } else if (item.kind === 'circle') {
    const [x, y] = item.center, r = item.radius;
    slide.shapes.add({geometry: 'ellipse', name: item.name,
      position: {left: x-r, top: y-r, width: 2*r, height: 2*r},
      fill: item.color, line: {fill: 'none', width: 0}});
  } else if (item.kind === 'path') {
    const xs = item.points.map(p => p[0]), ys = item.points.map(p => p[1]);
    const left = Math.min(...xs), top = Math.min(...ys);
    const width = Math.max(0.01, Math.max(...xs)-left), height = Math.max(0.01, Math.max(...ys)-top);
    const commands = item.points.map(([x,y], i) => ({[i === 0 ? 'moveTo' : 'lineTo']: {x:x-left,y:y-top}}));
    slide.shapes.add({geometry: 'custom', name: item.name,
      position: {left, top, width, height}, fill: 'none',
      line: {style: 'solid', fill: item.color, width: item.line_width},
      customPaths: [{width, height, commands}]});
  } else throw new Error(`Unsupported primitive: ${item.kind}`);
}
await fs.mkdir(path.dirname(path.resolve(outputPath)), {recursive:true});
const pptx = await PresentationFile.exportPptx(presentation);
await pptx.save(outputPath);
console.log(JSON.stringify({outputPath, nativeObjects:scene.elements.length, embeddedImages:0}));
