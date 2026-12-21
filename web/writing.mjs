import { flash } from './chrome.mjs';
import { arrows, directions, drawing } from './drawing.mjs';

export function setupWriter(alphabet, request, ready) {
  const get = id => document.getElementById(id);
  const form = get('writer');
  const input = get('message');
  const mode = get('space-mode');
  const dots = get('dot-policy');
  const choices = get('space-choices');
  const readButton = get('read-written');
  const saveButton = get('download-sheet');
  const grid = drawing(get('write-sheet'), alphabet);
  let sheet = null;
  let sequence = 0;
  let timer;
  let seed = Math.floor(Math.random() * 2 ** 32);
  const spaces = [];

  function option(direction, index) {
    return new Option(`${arrows[index]} ${directions[index]}`, direction);
  }

  if (mode) {
    mode.append(...alphabet.directions.map(option), new Option('Clockwise', 'clockwise'),
      new Option('Counterclockwise', 'counterclockwise'), new Option('Choose each space', 'interactive'));
    mode.value = 'e';
  }

  function manualSpaces(count) {
    if (!choices) return;
    choices.hidden = mode.value !== 'interactive';
    if (choices.hidden || choices.childElementCount === count) return;
    choices.replaceChildren();
    for (let index = 0; index < count; index++) {
      const label = document.createElement('label');
      label.textContent = `Space ${index + 1}`;
      const select = document.createElement('select');
      select.append(...alphabet.directions.map(option));
      spaces[index] ??= 'e';
      select.value = spaces[index];
      select.addEventListener('change', () => {
        spaces[index] = select.value;
        render();
      });
      label.append(select);
      choices.append(label);
    }
  }

  function setActions(enabled) {
    if (saveButton) saveButton.disabled = !enabled;
    if (readButton) readButton.disabled = !enabled;
  }

  function render(delay = 0) {
    const version = ++sequence;
    setActions(false);
    sheet = null;
    if (readButton) get('read-editor').disabled = true;
    clearTimeout(timer);
    timer = setTimeout(async () => {
      try {
        const result = await request('write', {
          text: input.value, mode: mode?.value ?? 'e', dots: dots?.value ?? 'never', seed, spaces,
        });
        if (version !== sequence) return;
        sheet = result.sheet;
        const count = sheet.cells.length;
        get('glyph-count').textContent = `${count} ${count === 1 ? 'glyph' : 'glyphs'}`;
        get('write-error').textContent = '';
        grid.draw(sheet);
        flash(get('write-sheet').firstElementChild);
        flash(get('glyph-count'));
        manualSpaces(result.spaces);
        setActions(count > 0);
        if (readButton) get('read-editor').disabled = count === 0;
        ready?.(sheet);
      } catch (error) {
        if (version !== sequence) return;
        get('write-error').textContent = error.message;
        get('glyph-count').textContent = '';
        grid.draw();
      }
    }, delay);
  }

  grid.draw();
  form.addEventListener('submit', event => event.preventDefault());
  input.addEventListener('input', () => render(100));
  mode?.addEventListener('change', () => render());
  dots?.addEventListener('change', () => {
    seed = Math.floor(Math.random() * 2 ** 32);
    render();
  });
  document.querySelectorAll('[data-example]').forEach(button => button.addEventListener('click', () => {
    input.value = button.dataset.example;
    render();
  }));
  saveButton?.addEventListener('click', async () => {
    if (!sheet) return;
    try {
      const svg = await request('svg', { sheet });
      const url = URL.createObjectURL(new Blob([svg], { type: 'image/svg+xml' }));
      const link = document.createElement('a');
      link.download = 'y-code.svg';
      link.href = url;
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (error) {
      get('write-error').textContent = error.message;
    }
  });
  render();
  return { current: () => sheet };
}
