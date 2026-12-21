import { flash } from './chrome.mjs';
import { arrows, describe, directions, downloadDrawing, drawing } from './drawing.mjs';

const point = step => step?.slice(0, 2) ?? null;

export function setupReader(alphabet, request, written) {
  const get = id => document.getElementById(id);
  const grid = drawing(get('read-sheet'), alphabet);
  const controls = get('reading-controls');
  const fileInput = get('sheet-file');
  const startChoice = get('start-choice');
  const errorLine = get('read-error');
  const fullText = get('read-complete');
  const save = get('download-step');
  let sheet = null;
  let trace = null;
  let step = 0;
  let reading = 0;
  let textRequest = 0;
  let candidates = [];

  function update() {
    let progress = null;
    if (trace?.steps.length) {
      const { steps, end } = trace;
      const count = steps.length;
      const current = step ? point(steps[step - 1]) : null;
      const to = step ? point(steps[step]) ?? end : point(steps[0]);
      progress = { current, to, visited: steps.slice(0, step).map(point) };
      get('step-count').textContent = `${step} / ${count} glyphs read`;
      get('step-back').disabled = step === 0;
      get('step-forward').disabled = step === count;
      get('step-reset').disabled = step === 0;
      if (step === 0) {
        get('step-details').textContent = 'The circle marks the first glyph.';
      } else {
        const value = steps[step - 1][2];
        const direction = value & alphabet.rotation;
        const { name, prefix } = describe(alphabet, value);
        const label = prefix ? `${name} prefix` : name;
        const skipped = Math.max(Math.abs(to[0] - current[0]), Math.abs(to[1] - current[1])) - 1;
        const movement = `${arrows[direction]} ${directions[direction]}`;
        const skip = skipped ? ` Skip ${skipped} previously read ${skipped === 1 ? 'cell' : 'cells'}.` : '';
        const stop = step === count ? ' The next unread cell is blank. Reading stops here.' : '';
        get('step-details').textContent = `${label} · ${movement}.${skip}${stop}`;
      }
    }
    grid.draw(sheet ?? undefined, progress);
    save.disabled = !trace?.steps.length;
  }

  async function showStep(index) {
    if (!trace || index < 0 || index > trace.steps.length) return;
    step = index;
    update();
    flash(get('step-details'));
    const id = ++textRequest;
    const output = get('decoded-text');
    output.textContent = '';
    if (!step) return;
    try {
      const text = await request('text', {
        values: trace.steps.slice(0, step).map(entry => entry[2]), finish: step === trace.steps.length,
      });
      if (id === textRequest) {
        output.textContent = text;
        flash(output);
      }
    } catch (error) {
      if (id === textRequest) errorLine.textContent = error.message;
    }
  }

  async function readFrom(starts) {
    const version = ++reading;
    ++textRequest;
    trace = null;
    step = 0;
    fullText.value = '';
    get('decoded-text').textContent = '';
    errorLine.textContent = '';
    controls.hidden = true;
    sheet = { ...sheet, starts };
    update();
    if (!starts.length || !sheet.cells.length) return;
    try {
      const result = await request('trace', { sheet });
      if (version !== reading) return;
      trace = result;
      fullText.value = result.text;
      controls.hidden = !trace.steps.length;
      if (trace.unread) {
        errorLine.textContent = `The path stops with ${trace.unread} unread ${trace.unread === 1 ? 'glyph' : 'glyphs'}.`;
      }
      update();
    } catch (error) {
      if (version === reading) errorLine.textContent = error.message;
    }
  }

  function setSheet(newSheet, label, starts = []) {
    sheet = newSheet;
    candidates = starts;
    get('read-source').textContent = label;
    get('starts-label').hidden = candidates.length <= 1;
    startChoice.replaceChildren(new Option('Choose a start', ''));
    candidates.forEach(([x, y], index) => startChoice.append(new Option(`(${x}, ${y})`, String(index))));
    readFrom(candidates.length === 1 ? candidates : newSheet.starts);
    if (!newSheet.cells.length) errorLine.textContent = 'The sheet is empty.';
    else if (!newSheet.starts.length && !candidates.length) errorLine.textContent = 'No starting cell reads the entire sheet.';
    else if (candidates.length > 1) get('read-source').textContent += ` · ${candidates.length} valid starts`;
  }

  function fromWriter() {
    const current = written();
    if (current?.cells.length) setSheet(current, 'Sheet from the writer');
    else {
      if (!sheet) update();
      errorLine.textContent = 'Write a message first, or open a Y Code SVG.';
    }
  }

  fileInput.addEventListener('change', async () => {
    const file = fileInput.files[0];
    fileInput.value = '';
    if (!file) return;
    if (file.size > 1024 * 1024) {
      errorLine.textContent = 'Choose a Y Code SVG smaller than 1 MiB.';
      return;
    }
    const version = ++reading;
    try {
      const opened = await request('open', { svg: await file.text() });
      if (version === reading) setSheet(opened.sheet, file.name, opened.candidates);
    } catch (error) {
      if (version === reading) errorLine.textContent = error.message;
    }
  });
  startChoice.addEventListener('change', () => readFrom(
    startChoice.value === '' ? [] : [candidates[Number(startChoice.value)]],
  ));
  get('open-sheet').addEventListener('click', () => fileInput.click());
  get('open-sheet').disabled = false;
  get('read-editor').addEventListener('click', fromWriter);
  get('step-back').addEventListener('click', () => showStep(step - 1));
  get('step-forward').addEventListener('click', () => showStep(step + 1));
  get('step-reset').addEventListener('click', () => showStep(0));
  save.addEventListener('click', () => {
    downloadDrawing(grid.exportStep(`Y Code reading step ${step}`), `y-code-step-${step}.svg`);
  });

  return { fromWriter, hasSheet: () => Boolean(sheet) };
}
