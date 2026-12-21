const searchBox = document.querySelector('.pattern-search');
if (searchBox) {
  const input = searchBox.querySelector('input');
  const normalize = value => value.normalize('NFKC').trim().toLowerCase();
  const cards = [...document.querySelectorAll('.pattern-index article')].map(card => ({
    card, title: normalize(card.querySelector('h2').textContent)
  }));
  function searchTitles() {
    const query = normalize(input.value);
    let shown = 0;
    for (const {card, title} of cards) {
      card.hidden = !title.includes(query);
      if (!card.hidden) shown++;
    }
    searchBox.querySelector('output').textContent = shown ? '' : '該当する作品はありません';
  }
  input.addEventListener('input', searchTitles);
  window.addEventListener('pageshow', searchTitles);
  searchBox.hidden = false;
  searchTitles();
}

const sheet = document.querySelector('.patterns #steps');
if (sheet) {
  const boxes = [...sheet.querySelectorAll('input')];
  const key = sheet.dataset.key;
  const countable = boxes.every(box => box.dataset.count);
  const warn = () => sheet.querySelector('small').textContent = 'この端末で進捗を保存・復元できません。';
  let saved = [];
  try {
    const values = JSON.parse(localStorage.getItem(key));
    if (Array.isArray(values)) saved = values;
  } catch { warn(); }
  for (const box of boxes) {
    box.disabled = false;
    box.checked = saved.includes(box.value);
  }
  function refresh(save) {
    const done = boxes.filter(box => box.checked);
    const stitches = done.reduce((sum, box) => sum + Number(box.dataset.count), 0);
    sheet.querySelector('output').textContent = done.length + ' / ' + boxes.length + ' 工程完了' +
      (countable ? '　' + stitches + '目' : '');
    if (save) {
      try {
        localStorage.setItem(key, JSON.stringify(done.map(box => box.value)));
      } catch { warn(); }
    }
  }
  sheet.querySelector('.progress').hidden = false;
  sheet.addEventListener('change', () => refresh(true));
  sheet.querySelector('button').onclick = () => {
    if (!confirm('この編み図のチェックをすべて解除しますか？')) return;
    boxes.forEach(box => box.checked = false);
    refresh(true);
  };
  refresh(false);
}
