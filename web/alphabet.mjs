import { flash } from './chrome.mjs';
import { arrows, describe, directions, glyphIcon } from './drawing.mjs';

const tips = ['None', 'A', 'B', 'A + B', 'C', 'A + C', 'B + C', 'A + B + C'];
const dotNames = ['left tip', 'right tip', 'stem tip', 'junction'];

function cell(tag, label, scope) {
  const node = document.createElement(tag);
  node.textContent = label;
  if (scope) node.scope = scope;
  return node;
}

export function setupAlphabet(alphabet) {
  const get = id => document.getElementById(id);
  const head = document.querySelector('#alphabet-chart thead');
  const body = document.querySelector('#alphabet-chart tbody');
  const dialog = get('glyph-dialog');
  const marks = [...alphabet.tip_bits, alphabet.junction];
  const preview = get('glyph-preview');
  const targets = get('dot-targets');
  const edit = get('experiment-toggle');
  const toggles = [...dialog.querySelectorAll('input[type="checkbox"]')];
  const dotButtons = alphabet.dots.map(([bit], index) => {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'dot-target';
    button.setAttribute('aria-label', `Toggle ${dotNames[index]} on glyph`);
    button.addEventListener('click', () => changeDot(bit));
    targets.append(button);
    return button;
  });
  const entries = [];
  let selected = 0;
  let value = 0;

  function update() {
    const reading = describe(alphabet, value);
    const direction = value & alphabet.rotation;
    const active = marks.flatMap((bit, index) => value & bit ? [dotNames[index]] : []);
    const icon = glyphIcon(value);
    get('glyph-shape').replaceChildren(icon);
    flash(get('glyph-shape'));
    flash(get('glyph-properties'));
    get('glyph-character').textContent = reading.prefix ? `${reading.display} ${reading.name} prefix` : reading.name;
    get('glyph-direction').textContent = `${arrows[direction]} ${directions[direction]}`;
    get('glyph-dots').textContent = active.join(', ') || 'None';
    get('glyph-value').textContent = `${value} · ${value.toString(2).padStart(7, '0')}`;
    toggles.forEach((toggle, index) => { toggle.checked = Boolean(value & marks[index]); });
    const angle = direction * Math.PI / 4;
    alphabet.dots.forEach(([bit, x, y, radius], index) => {
      const button = dotButtons[index];
      button.style.left = `${50 + (x * Math.cos(angle) - y * Math.sin(angle)) * 2.5}%`;
      button.style.top = `${50 + (x * Math.sin(angle) + y * Math.cos(angle)) * 2.5}%`;
      button.style.setProperty('--dot-diameter', `${radius * .3}rem`);
      button.setAttribute('aria-pressed', String(Boolean(value & bit)));
    });
  }

  function changeDot(bit) {
    value ^= bit;
    update();
  }

  function allowEditing(enabled) {
    edit.setAttribute('aria-checked', String(enabled));
    get('experiment').hidden = !enabled;
    targets.hidden = !enabled;
    preview.classList.toggle('editing', enabled);
  }

  function open(target) {
    selected = value = target;
    allowEditing(false);
    update();
    dialog.showModal();
  }

  function makeButton(target, junction) {
    const reading = describe(alphabet, target);
    const direction = target & alphabet.rotation;
    const button = document.createElement('button');
    button.type = 'button';
    button.className = junction ? 'glyph junction' : 'glyph';
    button.setAttribute('aria-label', `${reading.name}, ${directions[direction]}, ${junction ? 'junction dot' : 'base'}`);
    const label = document.createElement('span');
    label.textContent = reading.display;
    button.append(glyphIcon(target), label);
    button.addEventListener('click', () => open(target));
    entries.push({ button, reading, direction, value: target });
    return button;
  }

  const header = head.insertRow();
  header.append(cell('th', 'Tips', 'col'));
  alphabet.directions.forEach((direction, index) => {
    const heading = cell('th', `${arrows[index]} ${direction.toUpperCase()}`, 'col');
    heading.title = directions[index];
    header.append(heading);
  });
  for (const [rowIndex, tip] of tips.entries()) {
    const row = body.insertRow();
    row.append(cell('th', tip, 'row'));
    alphabet.directions.forEach((_, index) => {
      const target = rowIndex * alphabet.directions.length + index;
      const pair = row.insertCell();
      const form = document.createElement('div');
      form.className = 'glyph-pair';
      form.append(makeButton(target, false), makeButton(target | alphabet.junction, true));
      pair.append(form);
    });
  }

  function search() {
    const raw = get('glyph-search').value;
    const query = raw === ' ' ? raw : raw.trim();
    let count = 0;
    for (const entry of entries) {
      const { button, reading, direction, value } = entry;
      const terms = [reading.name, directions[direction], arrows[direction], String(value)];
      if (value & alphabet.junction) terms.push('junction dot');
      if (alphabet.optional.includes(value & ~alphabet.junction)) terms.push('optional dot');
      const singleLetter = /^\p{L}$/u.test(query);
      const match = !query || query === reading.char || query === reading.display ||
        (!singleLetter && terms.some(term => term.toLowerCase().includes(query.toLowerCase())));
      button.classList.toggle('dimmed', !match);
      button.tabIndex = match ? 0 : -1;
      count += Number(match);
    }
    get('match-count').textContent = query ? `${count} of 128 glyphs` : '128 glyphs';
    if (query) flash(get('match-count'));
  }

  function rotate(amount) {
    const rotation = ((value & alphabet.rotation) + amount + directions.length) % directions.length;
    value = (value & ~alphabet.rotation) | rotation;
    update();
  }

  get('glyph-search').addEventListener('input', search);
  edit.addEventListener('click', () => allowEditing(edit.getAttribute('aria-checked') !== 'true'));
  get('rotate-left').addEventListener('click', () => rotate(-1));
  get('rotate-right').addEventListener('click', () => rotate(1));
  get('restore-glyph').addEventListener('click', () => {
    value = selected;
    update();
  });
  toggles.forEach((toggle, index) => toggle.addEventListener('change', () => changeDot(marks[index])));
  search();
  const table = get('alphabet-chart');
  const scroller = table.closest('.chart-scroll');
  scroller.parentElement.querySelector('.glyph-loader').remove();
  scroller.hidden = false;
}
