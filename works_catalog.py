"""Render the public works catalog at build time."""
import json
import re

STATUS_LABELS = {
    "available": "販売可能",
    "sold": "販売済み（現物の購入不可）",
    "gifted": "贈呈済み（現物の購入不可）",
    "not_for_sale": "非売品（現物の購入不可）",
    None: "現物の販売状況は未確認",
}
ORDER_LABELS = {True: "受注制作可", False: "受注制作不可", None: "受注制作の可否は未確認"}
FACT_FIELDS = {
    "completedDate": "完成日", "material": "素材",
    "color": "色", "dimensions": "寸法", "technique": "制作方法",
}


def yen(amount):
    return f"{amount:,}円"


def duration(minutes):
    hours, remaining = divmod(minutes, 60)
    return (f"{hours}時間" if hours else "") + (f"{remaining}分" if remaining or not hours else "")


def render_work(item, e, image_url):
    material_cost = item.get("materialCost")
    minutes = item.get("productionMinutes")
    facts = [(label, item[field]) for field, label in FACT_FIELDS.items() if item.get(field)]
    facts.extend((label, value) for label, value in (item.get("attributes") or {}).items() if value.strip())
    cost_estimated = material_cost is not None and item.get("costEstimated")
    time_estimated = minutes is not None and item.get("timeEstimated")
    if material_cost is not None:
        facts.append(("材料費", yen(material_cost) + ("（概算）" if cost_estimated else "")))
    if minutes is not None:
        facts.append(("制作時間", duration(minutes) + ("以上" if item.get("productionTimeMinimum") else "") + ("（概算）" if time_estimated else "")))

    base_price = item.get("fixedBasePrice")
    price = f'<p class="catalog-price">{yen(base_price)}</p>' if base_price is not None else '<p class="catalog-price">価格未設定</p>'

    photos = []
    for photo in item.get("images") or []:
        src = photo["src"]
        url = e(image_url(src)) if src.startswith("assets/") else image_url(src)
        alt = e(photo.get("alt") or item["name"])
        photos.append(f'<a href="{url}"><img src="{url}" alt="{alt}" loading="lazy" decoding="async"></a>')

    details = ""
    if len(photos) > 1:
        details += f'<div class="catalog-more-photos">{"".join(photos[1:])}</div>'
    if item.get("description"):
        details += f'<p class="catalog-description">{e(item["description"])}</p>'
    if facts:
        rows = "".join(f"<div><dt>{e(label)}</dt><dd>{e(value)}</dd></div>" for label, value in facts)
        details += f'<dl class="catalog-facts">{rows}</dl>'
    if details:
        details = f'<details><summary>作品の詳細<span class="catalog-visually-hidden">（{e(item["name"])}）</span></summary>{details}</details>'

    return f"""<article class="catalog-work" id="work-{e(item['id'])}">
      {f'<div class="catalog-photo">{photos[0]}</div>' if photos else ''}
      <div class="catalog-work-body">
        {f'<p class="meta">{e(item["category"])}</p>' if item.get("category") else ''}
        <h3>{e(item['name'])}</h3>
        {price}{details}
      </div>
    </article>"""


def render_catalog(source, e, local, image_url):
    data = json.loads(source.read_text(encoding="utf-8"))
    ids = set()
    cards = []
    for item in data["works"]:
        work_id = item["id"]
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", work_id) or work_id in ids:
            raise ValueError(f"Invalid or duplicate catalog ID: {work_id}")
        ids.add(work_id)
        if not item["name"].strip():
            raise ValueError(f"{work_id}: name is required")
        if item.get("status") not in STATUS_LABELS:
            raise ValueError(f"{work_id}: invalid status")
        for field in ("materialCost", "productionMinutes", "fixedBasePrice"):
            value = item.get(field)
            if value is not None and (type(value) is not int or value < 0):
                raise ValueError(f"{work_id}: {field} must be a nonnegative integer or null")
        for field in ("madeToOrder", "costEstimated", "timeEstimated"):
            value = item.get(field)
            if value is not None and type(value) is not bool:
                raise ValueError(f"{work_id}: {field} must be a boolean or null")
        attributes = item.get("attributes")
        if attributes is not None and (
            not isinstance(attributes, dict)
            or any(not label.strip() or not isinstance(value, str) for label, value in attributes.items())
        ):
            raise ValueError(f"{work_id}: attributes must map nonempty labels to text")
        cards.append(render_work(item, e, image_url))

    if not cards:
        cards.append('<p class="empty">掲載作品を準備中です。</p>')

    return f"""<div class="page-heading catalog-heading">
      <p class="kicker">Works</p>
      <h1>作品カタログ</h1>
    </div>
    <section class="catalog" aria-labelledby="catalog-title">
      <div class="section-head"><h2 id="catalog-title">作品一覧</h2></div>
      <div class="catalog-grid">{"".join(cards)}</div>
      <ul class="link-list">
        <li><a href="{local('gallery/handwork/')}">手仕事の制作記録（Gallery）</a></li>
        <li><a href="{local('gallery/children/')}">子どもの制作ギャラリー</a></li>
      </ul>
    </section>
    <section class="content-section catalog-purchase" aria-labelledby="purchase-title">
      <h2 id="purchase-title">購入・制作について</h2>
      <p>価格は、材料費と制作時間（1時間あたり1,000円を目安）を参考に、作品ごとに設定しています。友人・知人は、表示価格の半額が目安になります。</p>
      <p>掲載作品を参考に制作を承ります。制作内容や完成時期については個別にご相談ください。作品や時期によっては、ご依頼をお受けできない場合があります。</p>
      <p>購入・制作をご希望の方は、直接お声がけください。</p>
    </section>
    <section class="catalog catalog-services" aria-labelledby="help-title">
      <div class="section-head"><h2 id="help-title">暮らしのお手伝い</h2></div>
      <div class="catalog-grid">
        <article class="catalog-work catalog-service" aria-labelledby="pc-help-title">
          <div class="catalog-work-body">
            <p class="meta">パソコン</p>
            <h3 id="pc-help-title">近所のパソコンお手伝い</h3>
            <p class="catalog-price">1回1時間まで1,000円</p>
            <p class="catalog-description">印刷や写真の取り込み、基本的な設定など、パソコンのちょっとした困りごとを一緒に解決します。</p>
            <p class="catalog-description">近隣の方を対象に、内容と日時が合う場合にお引き受けします。機器の分解修理やデータ復旧は対象外です。</p>
          </div>
        </article>
        <article class="catalog-work catalog-service" aria-labelledby="website-help-title">
          <div class="catalog-work-body">
            <p class="meta">Webサイト</p>
            <h3 id="website-help-title">教室や小さなお店の1ページサイト制作</h3>
            <p class="catalog-price">料金は事前にお見積もり</p>
            <p class="catalog-description">活動内容や営業時間、場所、連絡先などを、スマートフォンで見やすい1ページにまとめます。</p>
            <p class="catalog-description">写真や原稿はご用意いただき、Googleサイトを基本に、公開後はご自身で更新できる形でお渡しします。修正1回まで。決済や予約システムの開発、公開後の保守は含みません。</p>
            <p class="catalog-description">制作例：<a href="https://sites.google.com/view/yasushiikeda/">コブ道場</a></p>
          </div>
        </article>
      </div>
      <p class="catalog-services-contact">ご希望の方は、直接お声がけください。</p>
    </section>"""
