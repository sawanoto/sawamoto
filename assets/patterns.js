const filters = document.querySelector('.patterns .filters');
if (filters) {
  const search = filters.querySelector('input');
  const selects = [...filters.querySelectorAll('select')];
  const cards = [...document.querySelectorAll('.catalog article')].map(card => ({
    card, data: JSON.parse(card.dataset.filter), text: card.textContent.normalize('NFKC').toLowerCase()
  }));
  function filter() {
    const words = search.value.normalize('NFKC').toLowerCase().trim().split(/\s+/);
    let shown = 0;
    for (const {card, data, text} of cards) {
      card.hidden = !words.every(word => text.includes(word)) ||
        selects.some(s => s.value && !data[s.name].includes(s.value));
      if (!card.hidden) shown++;
    }
    filters.querySelector('output').textContent = shown ? shown + '件' : '該当する作品はありません';
  }
  filters.addEventListener('input', filter);
  filters.querySelector('button').onclick = () => {
    search.value = '';
    selects.forEach(s => s.selectedIndex = 0);
    filter();
  };
  filters.hidden = false;
  filter();
}

const sheet = document.querySelector('.patterns #steps');
if (sheet) {
  const boxes = [...sheet.querySelectorAll('input')];
  const key = sheet.dataset.key;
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
    const unknown = done.some(box => !box.dataset.count);
    const count = unknown && !stitches ? '未集計' : stitches + '目' + (unknown ? '＋未集計あり' : '');
    sheet.querySelector('output').textContent = done.length + ' / ' + boxes.length + ' 工程完了　' + count;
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
