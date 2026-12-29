"""Build the article's list first. Leaflet reads the same entries."""
from pathlib import Path
from html import escape as esc
START = [37.756071, 140.482127]  # Geoshape 072010400

PDF = "https://www.city.fukushima.fukushima.jp/material/files/group/57/kyoudoshi-{}.pdf"
CITY = "https://www.city.fukushima.fukushima.jp/machizukuri-kankyo/doro/1/9203.html"


def entry(row, local):
    name = row["name"]
    visit = row["visit"]
    coords = row["coords"]
    status = "訪問済み" if visit else "未訪問"
    color = "visited" if visit else "pending"
    if not coords or row.get("base_only"):
        color = "unknown"
    title = name + ("・" + row["place"] if row.get("bonus") else "道路元標")
    if row.get("base_only"):
        title += "（基部のみ）"
    location = row["place"] + ("（座標未特定）" if not coords else "")
    history = row.get("note") or (
        "碑に刻まれた内容から、郷土史愛好会がみなし道路元標と推定した。"
        if row.get("bonus") else f'合併前の{row["district"]}{name}の道路の起点を示した標。')
    attrs = link = record = ""
    if coords:
        pair = ",".join(map(str, coords))
        attrs = f' data-position="{esc(pair)}"'
        link = f'<br><a href="https://www.google.com/maps/search/?api=1&amp;query={esc(pair)}">Google マップで見る</a>'
    sources = [f'<a href="{CITY}">市の一覧・注釈</a>']
    for n in row["pdf"]:
        sources.append(f'<a href="{PDF.format(n)}">展示資料{n}（PDF・1頁）</a>')
    if row.get("source"):
        sources.append(f'<a href="{esc(row["source"])}">穴蔵（{esc(row["dates"])}）</a>')
    if name == "佐倉村":
        sources.append('<a href="https://benchmark.ifdef.jp/road/dourogenpyo/07/sinobugun/ritei_sakuramura.html">旧役場跡（2003-04-16）</a>')
    if name in ("佐倉村", "鎌田村", "野田村"):
        sources.append('<a href="https://www.fcp.or.jp/history/publication/shiryojoho/743">福島県歴史資料館</a>')
    if visit:
        record = f'<p>訪問日　{esc(visit["date"])}<br>{esc(visit.get("note", ""))}</p>'
        for photo in visit.get("photos", []):
            record += f'<img loading="lazy" src="{esc(local(photo["path"]))}" alt="{esc(photo["alt"])}">'
    return f"""<details class="{color}"{attrs}>
    <summary>{esc(title)}　{status}</summary>
    <div class="road-info" data-name="{esc(title)}" data-eligible="{int(not visit and not row.get("base_only"))}" data-bonus="{int(bool(row.get("bonus")))}">{esc(location)}<br>{esc(history)}{link}</div>
    {record}<small>資料　{" ／ ".join(sources)}</small></details>"""


def render_markers(rows, local):
    main = [r for r in rows if not r.get("bonus")]
    count = sum(bool(r["visit"]) for r in main)
    assets = local("assets/")
    routes = assets + "road-routes.json" if (Path(__file__).parent / "assets/road-routes.json").exists() else ""
    return f"""
    <link rel="stylesheet" href="{assets}leaflet/leaflet.css">
    <link rel="stylesheet" href="{assets}road-markers.css">
    <section id="roads">
    <h2>訪問記録　{count} / {len(main)} 地点（{count / len(main):.0%}）</h2>
    <span class="pending">未訪問</span>　<span class="visited">訪問済み</span>　
    <span class="unknown">位置未特定・基部のみ</span>
    <p>座標未特定の地点は一覧にのみ掲載。</p>
    <div id="road-map" hidden aria-label="道路元標の地図"></div>
    <p id="road-error" hidden>地図を読み込めない場合は下の一覧から各地点を確認できます。</p>
    <section id="tours" hidden data-start="{START[0]},{START[1]}" data-file="{routes}">
    <h2>土曜日の朝の巡り方</h2>
    <p>出発・帰着は<a href="https://geoshape.ex.nii.ac.jp/ka/resource/07/072010400.html">腰浜町の図形中心点</a>付近。『国勢調査町丁・字等別境界データセット』（CODH作成）「令和2年国勢調査町丁・字等別境界データ」（e-Stat）を加工 <a href="https://doi.org/10.20676/00000450">doi:10.20676/00000450</a>（<a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>）。</p>
    <form>
      <label>制限時間（分）<input name="limit" type="number" value="120" min="1" max="1440" required></label>
      <label>ラン（km/h）<input name="pedestrian" type="number" value="8" min="1" max="30" step="0.1" required></label>
      <label>自転車（km/h）<input name="bicycle" type="number" value="15" min="1" max="60" step="0.1" required></label>
      <label>観察・撮影（分／地点）<input name="stay" type="number" value="10" min="0" max="1440" required></label>
      <label>予備（分／回）<input name="reserve" type="number" value="10" min="0" max="1440" required></label>
      <label><input name="bonus" type="checkbox"> 荒井村も含める</label>
      <button>再計算</button>
    </form>
    <div role="status"></div><div id="tour-results"></div>
    <details><summary>計算方法と注意点</summary>
    訪問済み・基部のみ・座標未特定を除く。各地点の往復から始め、時間内で距離を最も短縮できる組から順に連結する近似計算。混合では各回ごとに移動手段を選ぶ。同距離なら回数の少ない案を優先。最短距離・最少回数は保証しない。
    <p>移動時間は道路距離と一定の速度からの推定。標高データは未取得。端点は道路上に合わせるため最大40mずれる。自転車の押し歩きや標柱までの徒歩や信号待ちは別途見込んでほしい。通行規制や工事は現地の表示を優先する。</p>
    Google マップの道順は計算結果と異なることがある。経由地の上限を考慮し、長い経路は分割している。
    <p>道路データ　<a href="https://download.geofabrik.de/asia/japan/tohoku.html">Geofabrik 東北</a> ／ <a href="https://www.openstreetmap.org/copyright">© OpenStreetMap contributors（ODbL）</a></p>
    </details></section>
    <h2>福島市と旧町村の道路元標</h2>
    {''.join(entry(r, local) for r in main)}
    <h2>番外編　荒井村のみなし道路元標</h2>
    <p>次の二つの橋は達成率に含めない。</p>
    {''.join(entry(r, local) for r in rows if r.get("bonus"))}
    <p>参考　<a href="https://drive.google.com/open?id=1VJuaZ8C1Ig7l2Cqkfvle0PG4_HMAYLnM&amp;usp=sharing">全国道路元標マップ</a></p>
    </section>
    <script defer src="{assets}leaflet/leaflet.js"></script>
    <script defer src="{assets}road-tours.js"></script>
    <script defer src="{assets}road-markers.js"></script>"""
