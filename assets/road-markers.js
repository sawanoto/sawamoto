(() => {
  const box = document.getElementById('road-map');
  const rows = document.querySelectorAll('#roads details[data-position]');
  const error = document.getElementById('road-error');
  const routes = window.initTours?.();
  if (!window.L || !rows.length) {
    error.hidden = false;
    return;
  }
  box.hidden = false;
  const map = L.map(box, {scrollWheelZoom: false});
  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>'
  }).on('tileerror', () => { error.hidden = false; }).addTo(map);

  const bounds = L.latLngBounds();
  for (const row of rows) {
    const position = row.dataset.position.split(',').map(Number);
    bounds.extend(position);
    const title = row.querySelector('summary').textContent;
    const popup = document.createElement('div');
    const heading = document.createElement('strong');
    heading.textContent = title;
    popup.append(heading, row.querySelector('.road-info').cloneNode(true));
    const icon = L.divIcon({className: 'road-pin ' + row.className, iconSize: [32, 32]});
    const pin = L.marker(position, {icon, title}).addTo(map);
    pin.on('add', () => pin.getElement().setAttribute('aria-label', title));
    pin.bindPopup(popup, {maxWidth: Math.min(280, box.clientWidth - 64), maxHeight: 220});
    const locate = document.createElement("button");
    locate.type = "button";
    locate.textContent = "地図で位置を確認";
    locate.addEventListener("click", () => {
      box.scrollIntoView({block: "center"});
      map.setView(position, 16, {animate: false});
      pin.openPopup();
    });
    row.querySelector(".road-info").after(locate);
  }
  map.fitBounds(bounds, {padding: [24, 24], maxZoom: 16});
  let overlay;
  routes?.addEventListener("tour", ({detail}) => {
    overlay?.remove();
    if (!detail) return;
    overlay = L.polyline(detail, {color: "#a43718", weight: 5}).addTo(map);
    map.fitBounds(overlay.getBounds(), {padding: [28, 28]});
    box.scrollIntoView({block: "center"});
  });
})();
