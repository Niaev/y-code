import { installPython } from './python-engine.mjs';
import { loadPyodide } from './runtime/pyodide.mjs';

const engine = (async () => {
  const runtime = new URL('./runtime/', import.meta.url);
  const pyodide = await loadPyodide({ indexURL: runtime.href });
  const response = await fetch(new URL('y-code-python.zip', runtime));
  if (!response.ok) throw new Error('Could not load the Y Code Python modules.');
  return installPython(pyodide, new Uint8Array(await response.arrayBuffer()));
})();

self.addEventListener('message', async ({ data: { id, request } }) => {
  try {
    const dispatch = await engine;
    self.postMessage({ id, ...JSON.parse(dispatch(JSON.stringify(request))) });
  } catch (error) {
    console.error(error);
    self.postMessage({ id, error: 'The Python engine could not complete the request.' });
  }
});
