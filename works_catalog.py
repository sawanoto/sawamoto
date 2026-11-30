"""Render the public works catalog at build time."""
import json
import re
from decimal import Decimal, ROUND_HALF_UP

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


def round_yen(amount):
    return int(Decimal(amount).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def duration(minutes):
    hours, remaining = divmod(minutes, 60)
    return (f"{hours}時間" if hours else "") + (f"{remaining}分" if remaining or not hours else "")


def render_work(item, hourly_rate, discount_percent, e, image_url):
    material_cost = item.get("materialCost")
    minutes = item.get("productionMinutes")
    facts = [(label, item[field]) for field, label in FACT_FIELDS.items() if item.get(field)]
    facts.extend((label, value) for label, value in (item.get("attributes") or {}).items() if value.strip())
    cost_estimated = material_cost is not None and item.get("costEstimated")
    time_estimated = minutes is not None and item.get("timeEstimated")
    if material_cost is not None:
        facts.append(("材料費", yen(material_cost) + ("（概算）" if cost_estimated else "")))
    if minutes is not None:
        facts.append(("制作時間", duration(minutes) + ("（概算）" if time_estimated else "")))

    base_price = item.get("fixedBasePrice")
    price_estimated = False
    if base_price is None and minutes is not None:
        reward = round_yen(Decimal(minutes) * hourly_rate / 60)
        facts.append(("制作報酬", yen(reward) + ("（概算）" if time_estimated else "")))
        if material_cost is not None:
            base_price = material_cost + reward
            price_estimated = cost_estimated or time_estimated

    price = '<p class="catalog-price">価格未設定</p>'
    if base_price is not None:
        friends_price = round_yen(Decimal(base_price) * (100 - discount_percent) / 100)
        estimate = "（概算）" if price_estimated else ""
        base_label = "基準価格" if item.get("status") == "available" else "参考基準価格"
        price = f'<dl class="catalog-price"><div><dt>{base_label}</dt><dd>{yen(base_price)}{estimate}</dd></div>'
        if item.get("status") == "available":
            price += f'<div><dt>友人・知人価格</dt><dd>{yen(friends_price)}{estimate}</dd></div>'
        price += '</dl>'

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
        <p class="catalog-status">{STATUS_LABELS[item.get('status')]}<br>{ORDER_LABELS[item.get('madeToOrder')]}</p>
        {price}{details}
      </div>
    </article>"""


def render_catalog(source, e, local, image_url):
    data = json.loads(source.read_text(encoding="utf-8"))
    hourly_rate = data["pricing"]["hourlyRate"]
    discount_percent = data["pricing"]["friendsDiscountPercent"]
    if type(hourly_rate) is not int or hourly_rate < 0:
        raise ValueError("Works pricing.hourlyRate must be a nonnegative integer")
    if type(discount_percent) is not int or not 0 <= discount_percent <= 100:
        raise ValueError("Works pricing.friendsDiscountPercent must be an integer from 0 to 100")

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
        cards.append(render_work(item, hourly_rate, discount_percent, e, image_url))

    if not cards:
        cards.append('<p class="empty">掲載作品を準備中です。</p>')

    return f"""<div class="page-heading catalog-heading">
      <p class="kicker">Works</p>
      <h1>作品カタログ</h1>
      <p>日々の暮らしのなかで制作した作品を紹介しています。いまは手編みの作品を掲載しています。</p>
      <p>基準価格は、材料費と制作時間（1時間あたり{yen(hourly_rate)}）から算出するか、作品ごとに設定しています。友人・知人の方には、基準価格の{discount_percent}％引きでお譲りしています。</p>
      <p>受注制作が可能な作品については、掲載作品を参考に制作を承ります。完成までにお時間をいただきます。制作内容や完成時期は個別にご相談ください。</p>
      <p>購入・制作をご希望の方は、直接お声がけください。</p>
    </div>
    <section class="catalog" aria-labelledby="catalog-title">
      <div class="section-head"><h2 id="catalog-title">作品一覧</h2></div>
      <div class="catalog-grid">{"".join(cards)}</div>
      <ul class="link-list">
        <li><a href="{local('gallery/handwork/')}">手仕事の制作記録（Gallery）</a></li>
        <li><a href="{local('gallery/children/')}">子どもの制作ギャラリー</a></li>
      </ul>
    </section>"""
