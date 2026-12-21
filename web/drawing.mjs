const SVG = 'http://www.w3.org/2000/svg';
export const directions = ['South', 'Southwest', 'West', 'Northwest', 'North', 'Northeast', 'East', 'Southeast'];
export const arrows = ['↓', '↙', '←', '↖', '↑', '↗', '→', '↘'];

function svgNode(name, attributes = {}) {
  const node = document.createElementNS(SVG, name);
  for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
  return node;
}

export function installGlyphs(alphabet) {
  const svg = svgNode('svg', { width: 0, height: 0, 'aria-hidden': 'true', class: 'definitions' });
  const defs = svgNode('defs');
  // The symbols come from the bundled Python renderer, never from uploaded SVG.
  defs.innerHTML = alphabet.symbols.join('');
  for (const stem of defs.querySelectorAll('g path')) stem.setAttribute('stroke', 'currentColor');
  for (const dot of defs.querySelectorAll('g circle')) dot.setAttribute('fill', 'currentColor');
  const marker = svgNode('marker', {
    id: 'step-arrow', markerWidth: 6, markerHeight: 6, refX: 5, refY: 3, orient: 'auto',
  });
  marker.append(svgNode('path', { d: 'M0 0L6 3L0 6Z', fill: '#8bccf4' }));
  defs.append(marker);
  svg.append(defs);
  document.body.prepend(svg);
}

function glyph(value, x = 0, y = 0) {
  return svgNode('use', { href: `#g${value}`, x, y });
}

export function glyphIcon(value) {
  const svg = svgNode('svg', { viewBox: '-20 -20 40 40', 'aria-hidden': 'true', class: 'glyph-icon' });
  svg.append(glyph(value));
  return svg;
}

export function downloadDrawing(data, filename) {
  const url = URL.createObjectURL(new Blob([data], { type: 'image/svg+xml' }));
  const link = document.createElement('a');
  link.download = filename;
  link.href = url;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function describe(alphabet, value) {
  const char = alphabet.characters[value];
  const prefix = alphabet.prefixes.includes(char);
  const names = {
    '': 'Silent move', ' ': 'Space', '\n': 'Newline', '\u0301': 'Acute accent',
    '\u0300': 'Grave accent', '\u0302': 'Circumflex', '\u0303': 'Tilde',
    '\u0308': 'Diaeresis', '\u0327': 'Cedilla',
  };
  const display = prefix ? '◌' + char : ({ '': '∅', ' ': '␣', '\n': '↵' }[char] ?? char);
  return { char, display, name: names[char] ?? char, prefix };
}

export function drawing(element, alphabet) {
  const cell = alphabet.cell;
  const embedded = Boolean(element.closest('.embed'));
  const patternId = `${element.id}-grid`;
  const center = coordinate => coordinate * cell + cell / 2;
  let resize = () => {};

  new ResizeObserver(() => resize()).observe(element);
  window.addEventListener('resize', () => resize());

  function draw(sheet = { cells: [], starts: [] }, progress = null, landing = -1) {
    const points = progress?.to ? [...sheet.cells, progress.to] : sheet.cells;
    const xs = points.length ? points.map(point => point[0]) : [0];
    const ys = points.length ? points.map(point => point[1]) : [0];
    const spanX = Math.max(...xs) - Math.min(...xs);
    const spanY = Math.max(...ys) - Math.min(...ys);
    const columns = Math.max(7, spanX + 3);
    const rows = Math.max(5, spanY + 3);
    const left = Math.min(...xs) - Math.floor((columns - spanX) / 2);
    const top = Math.min(...ys) - Math.floor((rows - spanY) / 2);
    const svg = svgNode('svg', {
      viewBox: [left * cell, top * cell, columns * cell, rows * cell].join(' '),
      role: 'img', 'aria-label': `Y Code grid, ${sheet.cells.length} glyphs`,
    });
    const rect = (x, y, attrs) => svgNode('rect', { x: x * cell, y: y * cell, width: cell, height: cell, ...attrs });
    const pattern = svgNode('pattern', { id: patternId, width: cell, height: cell, patternUnits: 'userSpaceOnUse' });
    pattern.append(svgNode('path', { d: `M${cell} 0H0V${cell}`, class: 'grid-line' }));
    const defs = svgNode('defs');
    defs.append(pattern);
    svg.append(defs, rect(left, top, {
      width: columns * cell, height: rows * cell, fill: `url(#${patternId})`,
    }));
    if (progress) {
      for (const [x, y] of progress.visited) svg.append(rect(x, y, { class: 'seen-cell' }));
      if (progress.to) svg.append(rect(...progress.to, { class: 'next-cell' }));
      if (progress.current) svg.append(rect(...progress.current, { class: 'current-cell' }));
    }
    for (const [index, [x, y, value]] of sheet.cells.entries()) {
      const mark = glyph(value, center(x), center(y));
      if (index === landing) mark.classList.add('glyph-landing');
      svg.append(mark);
    }
    for (const [x, y] of sheet.starts) {
      svg.append(svgNode('circle', { cx: center(x), cy: center(y), r: alphabet.ring, class: 'start-ring' }));
    }
    if (progress?.current && progress.to) {
      const [x, y] = progress.current;
      const [nx, ny] = progress.to;
      const dx = Math.sign(nx - x);
      const dy = Math.sign(ny - y);
      for (let sx = x + dx, sy = y + dy; sx !== nx || sy !== ny; sx += dx, sy += dy) {
        svg.append(rect(sx, sy, { class: 'skipped-cell' }));
      }
      svg.append(svgNode('line', {
        x1: center(x) + dx * 17, y1: center(y) + dy * 17,
        x2: center(nx) - dx * 17, y2: center(ny) - dy * 17,
        class: 'step-path', 'marker-end': 'url(#step-arrow)',
      }));
    }
    element.replaceChildren(svg);
    element.removeAttribute('aria-busy');
    let unit;
    resize = () => {
      const available = element.clientWidth;
      if (!available) return;
      const floor = embedded ? 18 : 22;
      const minHeight = embedded ? 144 : 244;
      const maxHeight = Math.max(minHeight, Math.min(embedded ? 340 : 780, innerHeight * (embedded ? .62 : .85)));
      const nextUnit = Math.max(floor, Math.floor(Math.min(embedded ? 36 : 52, available / columns, (maxHeight - 2) / rows)));
      if (nextUnit !== unit) {
        unit = nextUnit;
        svg.setAttribute('width', columns * unit);
        svg.setAttribute('height', rows * unit);
      }
      const height = Math.max(minHeight, Math.min(Math.floor(maxHeight), rows * unit + 2));
      element.style.setProperty('--sheet-height', `${height}px`);
    };
    resize();
    if (progress?.current && unit) {
      const [x, y] = progress.current;
      const grid = svg.getBoundingClientRect();
      const pane = element.getBoundingClientRect();
      const px = grid.left + (x - left + 0.5) * unit;
      const py = grid.top + (y - top + 0.5) * unit;
      if (px < pane.left + unit || px > pane.right - unit) {
        element.scrollLeft += px - pane.left - element.clientWidth / 2;
      }
      if (py < pane.top + unit || py > pane.bottom - unit) {
        element.scrollTop += py - pane.top - element.clientHeight / 2;
      }
    }
  }
  function exportSvg(title) {
    const svg = element.querySelector('svg');
    const copy = svg.cloneNode(true);
    const defs = copy.querySelector('defs');
    const references = new Set(Array.from(svg.querySelectorAll('use'), node => node.getAttribute('href')));
    if (svg.querySelector('[marker-end]')) references.add('#step-arrow');
    for (const id of references) defs.append(document.querySelector(id).cloneNode(true));
    copy.setAttribute('color', getComputedStyle(element).color);
    const [x, y, width, height] = svg.getAttribute('viewBox').split(' ');
    defs.after(svgNode('rect', { x, y, width, height, fill: getComputedStyle(element).backgroundColor }));
    const label = svgNode('title');
    label.textContent = title;
    copy.prepend(label);

    // Keep the sheet paint portable and omit the transient landing animation.
    const overlays = copy.querySelectorAll('[class]');
    svg.querySelectorAll('[class]').forEach((original, index) => {
      if (!original.classList.contains('glyph-landing')) {
        const paint = getComputedStyle(original);
        for (const property of ['fill', 'stroke', 'stroke-width', 'stroke-dasharray']) {
          overlays[index].setAttribute(property, paint.getPropertyValue(property));
        }
      }
      overlays[index].removeAttribute('class');
    });
    return new XMLSerializer().serializeToString(copy);
  }
  return { draw, exportSvg };
}
