import { flash } from './chrome.mjs';
import { arrows, directions, downloadDrawing, drawing } from './drawing.mjs';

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

  function render(delay = 0, inserted = false) {
    const version = ++sequence;
    setActions(false);
    sheet = null;
    if (readButton) get('read-editor').disabled = true;
    clearTimeout(timer);
    timer = setTimeout(async () => {
      try {
        const result = await request('write', {
          text: input.value, mode: mode?.value ?? 'e', dots: dots?.value ?? 'never', seed, spaces,
          prefix: inserted && input.selectionStart < input.value.length
            ? input.value.slice(0, input.selectionStart) : null,
        });
        if (version !== sequence) return;
        sheet = result.sheet;
        const count = sheet.cells.length;
        get('glyph-count').textContent = `${count} ${count === 1 ? 'glyph' : 'glyphs'}`;
        get('write-error').textContent = '';
        const landing = inserted ? result.landing ?? count - 1 : -1;
        grid.draw(sheet, null, landing);
        flash(get('write-sheet').closest('.sheet-panel') ?? get('write-sheet'));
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
        ready?.(null);
      }
    }, delay);
  }

  form.addEventListener('submit', event => event.preventDefault());
  input.addEventListener('input', event => render(100, !event.inputType?.startsWith('delete')));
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
      if (get('svg-preview').checked) {
        downloadDrawing(grid.exportSvg('Y Code website preview'), 'y-code-preview.svg');
      } else {
        downloadDrawing(await request('svg', { sheet }), 'y-code.svg');
      }
    } catch (error) {
      get('write-error').textContent = error.message;
    }
  });
  render();
  return { current: () => sheet };
}
