const documents = { usage: 'USAGE.md', specification: 'SPECIFICATION.md', roadmap: 'ROADMAP.md' };
const repository = 'https://github.com/Niaev/y-code/blob/master/';

function docSlug(text) {
  return text.trim().toLowerCase().replace(/[^\p{L}\p{N}\s_-]/gu, '').replace(/\s/g, '-');
}

export async function showDocument(name, anchor = '') {
  const article = document.getElementById('doc-article');
  if (!article) return;
  const offline = document.getElementById('offline-docs');
  if (!name || name === 'docs') name = 'specification';
  const file = documents[name];
  const revision = (article.dataset.revision ?? '') + '!';
  article.dataset.revision = revision;
  article.hidden = !file;
  for (const link of document.querySelectorAll('[data-doc-link]')) {
    if (link.dataset.docLink === name) link.setAttribute('aria-current', 'page');
    else link.removeAttribute('aria-current');
  }
  if (!file) return;
  article.textContent = 'Loading documentation…';
  try {
    let markdown;
    let images = {};
    if (offline) {
      const bundle = JSON.parse(offline.textContent);
      markdown = bundle.documents[name];
      images = bundle.images;
    } else {
      const source = await fetch(`./manual/${file}`);
      if (!source.ok) throw new Error('Could not load documentation.');
      markdown = await source.text();
    }
    if (article.dataset.revision !== revision) return;

    // Only the repository's packaged documentation is rendered here.
    const template = document.createElement('template');
    template.innerHTML = globalThis.marked.parse(markdown);
    const content = template.content;
    const counts = new Map();
    for (const heading of content.querySelectorAll('h1, h2, h3, h4, h5, h6')) {
      const slug = docSlug(heading.textContent);
      const times = counts.get(slug) ?? 0;
      counts.set(slug, times + 1);
      heading.id = times ? `${slug}-${times}` : slug;
    }
    for (const image of content.querySelectorAll('img[src]')) {
      const src = image.getAttribute('src');
      if (images[src]) image.setAttribute('src', images[src]);
    }
    for (const link of content.querySelectorAll('a[href]')) {
      const href = link.getAttribute('href');
      const [path, hash = ''] = href.split('#');
      const target = Object.keys(documents).find(key => documents[key] === path);
      if (target) link.href = offline ? `#${target}${hash ? '/' + hash : ''}` : `./${target}.html${hash ? '#' + hash : ''}`;
      else if (!path && offline) link.href = `#${name}/${hash}`;
      else if (images[path]) {
        link.href = images[path];
        link.download = path.split('/').at(-1);
      }
      else if (path && !/^(?:[a-z]+:|\/\/|imgs\/)/i.test(path)) link.href = repository + href;
    }
    for (const table of content.querySelectorAll('table')) {
      const scroller = document.createElement('div');
      scroller.className = 'doc-table';
      table.before(scroller);
      scroller.append(table);
    }
    const alphabetImage = content.querySelector('img[alt^="All 128 glyphs"]');
    if (name === 'specification' && alphabetImage) {
      const link = document.createElement('a');
      link.className = 'button alphabet-doc-link';
      link.href = offline ? '#alphabet' : './alphabet.html';
      link.textContent = 'Interact with the alphabet →';
      alphabetImage.closest('p').before(link);
    }
    article.replaceChildren(content);
    const destination = anchor || (!offline ? location.hash.slice(1) : '');
    if (destination) document.getElementById(decodeURIComponent(destination))?.scrollIntoView();
  } catch (error) {
    if (article.dataset.revision === revision) article.textContent = error.message;
  }
}
