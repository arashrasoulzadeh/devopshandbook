const search = document.querySelector('#search');
const results = document.querySelector('#results');
const normalize = (text) => text.normalize('NFKC').toLowerCase()
  .replace(/ي|ى/g, 'ی').replace(/ك/g, 'ک').replace(/[\u064b-\u065f]/g, '')
  .replace(/\u200c/g, ' ').trim();

if (search) {
  search.closest('.search').hidden = false;
  const fullIndex = fetch('/assets/search.json').then(response => {
    if (!response.ok) throw new Error('Search index unavailable');
    return response.json();
  }).catch(() => ({}));
  const grid = document.querySelector('.grid');
  const pagination = document.querySelector('.pagination');
  const template = document.querySelector('#archive-search-cards');
  const pageCards = [...grid.children];
  const archiveCards = template ? [...template.content.cloneNode(true).children] : pageCards;
  let cards = pageCards;
  let index = {};
  const filter = () => {
    const terms = normalize(search.value).split(/\s+/).filter(Boolean);
    const active = terms.length > 0;
    const displayed = active ? archiveCards : pageCards;
    if (cards !== displayed) {
      cards = displayed;
      grid.replaceChildren(...cards);
    }
    if (pagination) pagination.hidden = active;
    let count = 0;
    for (const card of cards) {
      const text = normalize(index[card.dataset.post] ?? card.textContent);
      card.hidden = !terms.every(term => text.includes(term));
      if (!card.hidden) count++;
    }
    results.hidden = !terms.length;
    results.textContent = count ? `${count.toLocaleString('fa-IR')} مقاله پیدا شد` : 'مقاله‌ای پیدا نشد.';
  };
  search.addEventListener('input', filter);
  fullIndex.then(data => { index = data; filter(); });
  const focusSearch = () => {
    if (location.hash === '#search') search.focus({ preventScroll: true });
  };
  window.addEventListener('hashchange', focusSearch);
  focusSearch();
}

for (const block of document.querySelectorAll('.prose pre')) {
  if (!navigator.clipboard) continue;
  const button = document.createElement('button');
  button.className = 'copy';
  button.type = 'button';
  button.textContent = 'کپی کد';
  button.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(block.textContent);
      button.textContent = 'کپی شد';
    } catch {
      button.textContent = 'کپی انجام نشد';
    }
    setTimeout(() => { button.textContent = 'کپی کد'; }, 1800);
  });
  const wrapper = document.createElement('div');
  wrapper.className = 'code-block';
  block.before(wrapper);
  wrapper.append(button, block);
}
