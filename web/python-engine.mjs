export function installPython(pyodide, modules) {
  pyodide.FS.writeFile('/y-code-python.zip', modules);
  pyodide.runPython("import sys\nsys.path.insert(0, '/y-code-python.zip')\nfrom utils.web_bridge import dispatch");
  return pyodide.globals.get('dispatch');
}

function bundledBytes(encoded) {
  if (Uint8Array.fromBase64) return Uint8Array.fromBase64(encoded);
  const decoded = atob(encoded);
  const bytes = new Uint8Array(decoded.length);
  for (let index = 0; index < decoded.length; index++) bytes[index] = decoded.charCodeAt(index);
  return bytes;
}

function bundleURL(encoded, type) {
  return URL.createObjectURL(new Blob([bundledBytes(encoded)], { type }));
}

export async function connectEmbeddedPython(element) {
  const assets = JSON.parse(element.textContent);
  element.remove();
  const loader = bundleURL(assets['pyodide.mjs'], 'text/javascript');
  const module = bundleURL(assets['pyodide.asm.mjs'], 'text/javascript');
  const stdLibURL = bundleURL(assets['python_stdlib.zip'], 'application/zip');
  const indexURL = 'https://y-code.invalid/runtime/';
  const originalFetch = globalThis.fetch;

  try {
    const { loadPyodide } = await import(loader);
    const { default: createPyodideModule } = await import(module);
    // Pyodide asks for its Wasm at indexURL. The standalone file answers
    // this request from the embedded bytes without a network connection.
    globalThis.fetch = (resource, options) => String(resource) === indexURL + 'pyodide.asm.wasm'
      ? Promise.resolve(new Response(bundledBytes(assets['pyodide.asm.wasm']), {
        headers: { 'Content-Type': 'application/wasm' },
      }))
      : originalFetch.call(globalThis, resource, options);
    const pyodide = await loadPyodide({
      indexURL,
      createPyodideModule,
      lockFileContents: new TextDecoder().decode(bundledBytes(assets['pyodide-lock.json'])),
      stdLibURL,
    });
    const dispatch = installPython(pyodide, bundledBytes(assets['y-code-python.zip']));
    return async (action, data = {}) => {
      const { result, error } = JSON.parse(dispatch(JSON.stringify({ action, ...data })));
      if (error) throw new Error(error);
      return result;
    };
  } finally {
    globalThis.fetch = originalFetch;
    for (const url of [loader, module, stdLibURL]) URL.revokeObjectURL(url);
  }
}
