// Directed savings heuristic. All distances in metres, all times in minutes.
function planTours(ids, modes, legs, settings) {
  const missing = [], overtime = [], trips = [];
  function best(order) {
    let result;
    for (const mode of modes) {
      const stops = [0, ...order, 0];
      const edges = stops.slice(1).map((to, i) => legs[mode][stops[i]][to]);
      if (edges.some(edge => !edge)) continue;
      const meters = edges.reduce((sum, edge) => sum + edge[0], 0);
      const move = meters * 0.06 / settings[mode];
      const stay = settings.stay * order.length;
      const total = move + stay + settings.reserve;
      if (total <= settings.limit && (!result || meters < result.meters)) {
        result = {order, mode, meters, move, stay, total, edges};
      }
    }
    return result;
  }
  for (const id of ids) {
    const trip = best([id]);
    if (trip) trips.push(trip);
    else if (modes.every(m => legs[m][0][id] && legs[m][id][0])) overtime.push(id);
    else missing.push(id);
  }
  while (trips.length > 1) {
    let merge;
    for (let i = 0; i < trips.length; i++) {
      for (let j = 0; j < trips.length; j++) {
        if (i === j) continue;
        const a = trips[i], b = trips[j];
        for (const left of [a.order, [...a.order].reverse()]) {
          for (const right of [b.order, [...b.order].reverse()]) {
            const trip = best(left.concat(right));
            if (!trip) continue;
            const saving = a.meters + b.meters - trip.meters;
            if (saving >= 0 && (!merge || merge.saving < saving)) merge = {i, j, saving, trip};
          }
        }
      }
    }
    if (!merge) break;
    trips[merge.i] = merge.trip;
    trips.splice(merge.j, 1);
  }
  return {trips, missing, overtime, meters: trips.reduce((s,t) => s+t.meters, 0)};
}

if (typeof module !== 'undefined') module.exports = planTours;

function initTours() {
  const panel = document.getElementById('tours');
  const form = panel.querySelector('form');
  const status = panel.querySelector('[role=status]');
  const results = document.getElementById('tour-results');
  const modes = {pedestrian:'ラン', bicycle:'自転車'};
  const start = panel.dataset.start;
  let data;
  const rows = [...document.querySelectorAll('#roads details > .road-info')].map(info => ({
    name: info.dataset.name, eligible: info.dataset.eligible === '1',
    bonus: info.dataset.bonus === '1', pos: info.parentElement.dataset.position
  }));
  const names = ['腰浜町'], positions = [start];
  const add = (parent, tag, text) => {
    const element = document.createElement(tag);
    element.textContent = text;
    parent.append(element);
    return element;
  };
  function links(parent, stops, mode) {
    for (let i = 0; i < stops.length - 1; i += 4) {
      const segment = stops.slice(i,i+5).map(id => positions[id]);
      const params = new URLSearchParams({
        api: 1, origin: segment[0], destination: segment.at(-1),
        travelmode: mode === 'pedestrian' ? 'walking' : 'bicycling'
      });
      if (segment.length > 2) params.set('waypoints', segment.slice(1,-1).join('|'));
      const part = stops.length > 5 ? ' ' + (i/4+1) : '';
      add(parent,'a', 'Google マップ（' + modes[mode] + part + '）').href =
        'https://www.google.com/maps/dir/?' + params;
    }
  }
  function draw(lines) {
    panel.dispatchEvent(new CustomEvent('tour',{detail:lines}));
  }
  function render() {
    draw(null);
    results.replaceChildren();
    const settings = Object.fromEntries([...new FormData(form)].map(([k,v]) => [k,Number(v)]));
    const selected = rows.filter(r => r.eligible && (!r.bonus || form.elements.bonus.checked));
    const ids = [], unknown = [];
    positions.length = names.length = 1;
    for (const row of selected) {
      if (!row.pos) { unknown.push(row.name); continue; }
      names.push(row.name);
      ids.push(positions.push(row.pos)-1);
    }
    if (unknown.length) add(results,'p','座標未特定　' + unknown.join('、'));
    if (!ids.length) { status.textContent = '計算対象の未訪問地点はありません。'; return; }
    const fileIndex = positions.map(pos => data?.points.findIndex(p => p.join(',') === pos) ?? -1);
    const legs = {};
    for (const mode of Object.keys(modes)) {
      legs[mode] = fileIndex.map(i => fileIndex.map(j => data?.[mode]?.[i]?.[j] ?? null));
    }
    const unresolved = ids.filter(i => !Object.keys(modes).some(m => legs[m][0][i] && legs[m][i][0]));
    status.textContent = '未訪問・座標あり ' + ids.length + '地点。' + (data ?
      '道路データ取得日 ' + data.date + '。' : '道路データ未取得のため距離・時間・回数は未計算です。');
    if (!data) {
      const available = Math.max(0, settings.limit - settings.stay - settings.reserve);
      add(results,'p','1地点を訪ねる場合、移動に使えるのは最大' + available +
        '分。往復距離の上限はラン約' + (available*settings.pedestrian/60).toFixed(1) +
        'km、自転車約' + (available*settings.bicycle/60).toFixed(1) + 'km。');
    }
    if (data) {
      const source = add(results,'a','経路データ（JSON・ODbL）');
      source.href = panel.dataset.file;
      for (const group of [['pedestrian'],['bicycle'],Object.keys(modes)]) {
        const {trips, missing, overtime, meters} = planTours(ids,group,legs,settings);
        const title = modes[group[0]] && group.length === 1 ? modes[group[0]] : '混合';
        const count = ids.length - missing.length - overtime.length;
        add(results,'h3', title + '　' + count + '地点' +
          (count ? ' ／ ' + trips.length + '回 ／ ' + meters + 'm' : '（計画なし）'));
        trips.forEach((t,i) => {
          const block = add(results,'details','');
          const stops = [0,...t.order,0];
          add(block,'summary',(i+1)+'回目　'+modes[t.mode]+'　'+t.meters+'m ／ 約'+Math.ceil(t.total)+'分');
          add(block,'p',stops.map(s=>names[s]).join(' → '));
          add(block,'p','移動 約'+Math.ceil(t.move)+'分・滞在 '+t.stay+'分・予備 '+settings.reserve+'分');
          if (window.L) add(block,'button','地図で経路を見る').onclick = () => draw(t.edges.map(edge=>edge[1]));
          links(block,stops,t.mode);
        });
        if (overtime.length) add(results,'p','単独往復で時間超過　'+overtime.map(i=>names[i]).join('、'));
        if (missing.length) add(results,'p','往復経路不足（時間超過との併存を含む）　'+missing.map(i=>names[i]).join('、'));
      }
    }
    if (unresolved.length) {
      const fallback = add(results,'details','');
      add(fallback,'summary','往復経路未取得 '+unresolved.length+'地点を個別に調べる');
      for (const i of unresolved) {
        add(fallback,'p',names[i]);
        for (const mode of Object.keys(modes)) links(fallback,[0,i,0],mode);
      }
    }
  }
  form.onsubmit = event => { event.preventDefault(); render(); };
  panel.hidden = false;
  render();
  if (panel.dataset.file) fetch(panel.dataset.file).then(r=>r.json()).then(file=>{
    const validPoint = p => Array.isArray(p) && p.length === 2 &&
      p.every(Number.isFinite) && Math.abs(p[0]) <= 90 && Math.abs(p[1]) <= 180;
    const validLeg = leg => leg === null || (Array.isArray(leg) && Number.isInteger(leg[0]) &&
      leg[0] > 0 && Array.isArray(leg[1]) && leg[1].length >= 2 && leg[1].every(validPoint));
    if (!file.points.every(validPoint) || file.points[0].join(',') !== start ||
        !/^\d{4}-\d\d-\d\d$/.test(file.date) ||
        !Object.keys(modes).every(m => file[m].every(row=>row.every(validLeg)))) throw Error();
    data = file;
    if (form.checkValidity()) render();
  }).catch(()=> { data = null; render(); });
  return panel;
}
