import { loadPyodide } from './runtime/pyodide.mjs';

const engine = (async () => {
  const pyodide = await loadPyodide({ indexURL: new URL('./runtime/', import.meta.url).href });
  const response = await fetch(new URL('./runtime/y-code-python.zip', import.meta.url));
  if (!response.ok) throw new Error('Could not load the Y Code Python modules.');
  pyodide.FS.writeFile('/y-code-python.zip', new Uint8Array(await response.arrayBuffer()));
  pyodide.runPython("import sys\nsys.path.insert(0, '/y-code-python.zip')\nfrom utils.web_bridge import dispatch");
  return pyodide.globals.get('dispatch');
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
