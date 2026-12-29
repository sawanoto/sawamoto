"""Build the article's list first. Leaflet reads the same entries."""
from datetime import date
from html import escape as esc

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
        day = date.fromisoformat(visit["date"])
        record = f'<p>訪問日：<time datetime="{day}">{day.year}年{day.month}月{day.day}日</time></p>'
        record += "".join(f"<p>{esc(line)}</p>" for line in visit.get("note", "").splitlines() if line.strip())
        for photo in visit.get("photos", []):
            src = esc(local(photo["path"]))
            record += f'<a href="{src}"><img loading="lazy" src="{src}" alt="{esc(photo["alt"])}"></a>'
    return f"""<details class="{color}"{attrs}>
    <summary>{esc(title)}　{status}</summary>
    <div class="road-info">{esc(location)}<br>{esc(history)}{link}</div>
    {record}<small>資料　{" ／ ".join(sources)}</small></details>"""


def render_markers(rows, local):
    main = [r for r in rows if not r.get("bonus")]
    count = sum(bool(r["visit"]) for r in main)
    assets = local("assets/")
    return f"""
    <link rel="stylesheet" href="{assets}leaflet/leaflet.css">
    <link rel="stylesheet" href="{assets}road-markers.css">
    <section id="roads">
    <h2>訪問記録　{count} / {len(main)} 地点（{count / len(main):.0%}）</h2>
    <span class="pending">未訪問</span>　<span class="visited">訪問済み</span>　
    <span class="unknown">位置未特定・基部のみ</span>
    <div id="road-map" hidden aria-label="道路元標の地図"></div>
    <p id="road-error" hidden>地図を読み込めない場合は下の一覧から各地点を確認できます。</p>
    <p>座標未特定の地点は一覧のみ。地図の印は「穴蔵」の調査時点の位置で、現在の所在地と異なる場合があります。</p>
    <h2>福島市と旧町村の道路元標</h2>
    {''.join(entry(r, local) for r in main)}
    <h2>番外編　荒井村のみなし道路元標</h2>
    <p>次の二つの橋は達成率に含めない。</p>
    {''.join(entry(r, local) for r in rows if r.get("bonus"))}
    <p>参考　<a href="{CITY}">福島市の一覧・西福島郷土史愛好会の展示資料（2016〜2017年度）</a> ／ <a href="https://drive.google.com/open?id=1VJuaZ8C1Ig7l2Cqkfvle0PG4_HMAYLnM&amp;usp=sharing">全国道路元標マップ</a></p>
    </section>
    <script defer src="{assets}leaflet/leaflet.js"></script>
    <script defer src="{assets}road-markers.js"></script>"""
