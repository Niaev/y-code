import { setupAlphabet } from './alphabet.mjs';
import { rotateTip, setupChrome } from './chrome.mjs';
import { showDocument } from './docs.mjs';
import { directions, installGlyphs } from './drawing.mjs';
import { setupHologram } from './hologram.mjs';
import { connectEmbeddedPython } from './python-engine.mjs';
import { setupReader } from './reader.mjs';
import { setupWriter } from './writing.mjs';

const get = id => document.getElementById(id);
const startup = get('startup');
const root = document.documentElement;

function connectWorker() {
  const worker = new Worker(new URL('./python.mjs', import.meta.url), { type: 'module' });
  const requests = new Map();
  let runtimeError;
  let serial = 0;

  worker.addEventListener('message', ({ data: { id, result, error } }) => {
    const pending = requests.get(id);
    requests.delete(id);
    if (!pending) return;
    if (error) pending.reject(new Error(error));
    else pending.resolve(result);
  });
  worker.addEventListener('error', () => {
    runtimeError = new Error('Y Code could not load. Reload the page to try again.');
    for (const { reject } of requests.values()) reject(runtimeError);
    requests.clear();
  });

  return function request(action, data = {}) {
    if (runtimeError) return Promise.reject(runtimeError);
    return new Promise((resolve, reject) => {
      const id = ++serial;
      requests.set(id, { resolve, reject });
      worker.postMessage({ id, request: { action, ...data } });
    });
  };
}

function setupWorkshop() {
  const tabs = ['write', 'read'];
  let reader;
  let writer;
  let settled = false;

  function showReading() {
    if (settled && location.hash === '#read' && !reader.hasSheet()) reader.fromWriter();
  }

  function showTab() {
    const selected = location.hash === '#read' ? 'read' : 'write';
    for (const tab of tabs) {
      get(tab).hidden = tab !== selected;
      const button = get(`tab-${tab}`);
      button.setAttribute('aria-selected', String(tab === selected));
      button.tabIndex = tab === selected ? 0 : -1;
    }
    showReading();
  }

  function selectTab(tab) {
    history.pushState(null, '', '#' + tab);
    showTab();
    if (root.dataset.page === 'offline') showOfflineView();
  }

  get('read-written').addEventListener('click', () => {
    reader.fromWriter();
    selectTab('read');
  });
  for (const tab of tabs) {
    const button = get(`tab-${tab}`);
    button.addEventListener('click', () => selectTab(tab));
    button.addEventListener('keydown', event => {
      if (!['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) return;
      event.preventDefault();
      const target = { Home: 'write', End: 'read' }[event.key] ?? (tab === 'write' ? 'read' : 'write');
      selectTab(target);
      get(`tab-${target}`).focus();
    });
  }
  window.addEventListener('hashchange', showTab);
  showTab();
  return (alphabet, request) => {
    reader = setupReader(alphabet, request, () => writer.current());
    writer = setupWriter(alphabet, request, () => {
      settled = true;
      showReading();
    });
    rotateTip(alphabet.directions, directions);
  };
}

function showOfflineView() {
  const [route, anchor] = location.hash.slice(1).split('/');
  const selected = ['docs', 'usage', 'specification', 'roadmap'].includes(route)
    ? 'docs' : route === 'alphabet' ? 'alphabet' : 'workshop';
  root.dataset.view = selected;
  for (const page of ['workshop', 'alphabet', 'docs']) get(page).hidden = page !== selected;
  for (const link of document.querySelectorAll('[data-nav]')) {
    if (link.dataset.nav === selected) link.setAttribute('aria-current', 'page');
    else link.removeAttribute('aria-current');
  }
  if (selected === 'docs') showDocument(route, anchor);
}

setupChrome();
setupHologram(get('enter-hologram'));
const initializeWorkshop = get('tab-write') ? setupWorkshop() : null;
if (root.dataset.page === 'offline') {
  showOfflineView();
  window.addEventListener('hashchange', showOfflineView);
}
if (root.dataset.page === 'docs') {
  showDocument(root.dataset.document);
} else {
  try {
    if (location.protocol === 'file:' && !get('offline-python')) {
      throw new Error('Run python3 index.py web or open the standalone HTML from the web build.');
    }
    const standalone = get('offline-python');
    // Module worker entry points can be blocked for an opaque file origin.
    const request = standalone ? await connectEmbeddedPython(standalone) : connectWorker();
    const alphabet = await request('alphabet');
    installGlyphs(alphabet);
    startup.hidden = true;
    if (get('alphabet-chart')) setupAlphabet(alphabet);
    initializeWorkshop?.(alphabet, request);
    if (root.dataset.page === 'embed') setupWriter(alphabet, request);
  } catch (error) {
    startup.textContent = error.message;
    startup.hidden = false;
    for (const loader of document.querySelectorAll('.glyph-loader')) {
      loader.parentElement.removeAttribute('aria-busy');
      loader.remove();
    }
  }
}
