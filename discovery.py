"""Build navigation exclusively from published records."""
from collections import defaultdict
from html import escape as e

VISITS = 'support-center-visits'
EVENTS = {
    'new-year': ('お正月', '正月'),
    'setsubun': ('節分',),
    'hina': ('ひな祭り', 'ひなまつり', '雛祭り'),
    'tango': ('端午の節句', 'こどもの日'),
    'tanabata': ('七夕',),
    'moon': ('お月見', '月見', '十五夜'),
    'halloween': ('ハロウィン',),
    'christmas': ('クリスマス',),
}


def center_name(item):
    # Keep the venue in the visit record, but group outreach visits by organizer.
    name = item.get('center', '').split('（会場：')[0]
    if item['slug'] == 'watari-flute-concert' and 'さくら支援センター' in item['title']:
        return 'さくら子育て支援センター'
    return {
        '北信支援センター': 'ほくしん子育て支援センター（北信支援センター）',
        'みんなの家＠ふくしま': 'こども支援センターみんなの家＠ふくしま',
    }.get(name, name)


def visit_link(item, local):
    href = local(f'writing/{item["slug"]}/')
    return f'<li><a href="{href}">{e(item["title"])}</a>（{e(item["visit_date"])}）</li>'


def visit_index(visits, local):
    centers = defaultdict(list)
    activities = defaultdict(list)
    for item in visits:
        centers[center_name(item)].append(item)
        for word in ('リトミック', '親子体操', '自由開放', '制作遊び', '室内遊び'):
            if word in item['activity'] or word in item.get('play_type', '') or word in item.get('tags', []):
                activities[word].append(item)

    def groups(items):
        return ''.join(
            f'<details><summary>{e(name)}（{len(entries)}件）</summary>'
            f'<ul>{"".join(visit_link(i, local) for i in entries)}</ul></details>'
            for name, entries in sorted(items.items())
        )

    return (f'<div class="visit-index"><section><h2>施設から探す</h2>{groups(centers)}</section>'
            f'<section><h2>遊びから探す</h2>{groups(activities)}</section></div>')


def nearby_visits(item, visits, local):
    if item.get('series_id') != VISITS:
        return ''
    others = [v for v in visits if v['id'] != item['id'] and v['id'] not in item.get('article_ids', [])]
    same = [v for v in others if center_name(v) == center_name(item)]
    heading = '同じ施設の訪問記'
    if not same:
        same = [v for v in others if v['activity'] == item['activity']]
        heading = '同じ遊びの訪問記'
    if not same:
        return ''
    links = ''.join(visit_link(v, local) for v in same[:3])
    return f'<aside class="related"><h2>{heading}</h2><ul>{links}</ul></aside>'


def event_sections(articles, patterns, local):
    """Return static sections and links keyed by the participating page paths."""
    sections = []
    links = defaultdict(list)
    for slug, names in EVENTS.items():
        label = names[0]
        groups = defaultdict(list)
        for item in articles:
            if any(name in item['title'] or name in item.get('activity', '') or name in item.get('tags', [])
                   for name in names):
                groups['記事'].append((f'writing/{item["slug"]}/', item['title']))
        for pattern in patterns:
            if pattern.get('groups') and pattern.get('season') in names:
                groups['編み図'].append((f'patterns/{pattern["slug"]}/', pattern['title']))
        if sum(map(len, groups.values())) < 2:
            continue
        html = f'<section id="{slug}"><h2>{label}</h2>'
        for kind, entries in groups.items():
            html += f'<h3>{kind}</h3><ul>'
            for path, title in entries:
                html += f'<li><a href="{local(path)}">{e(title)}</a></li>'
                links[path].append(f'<a href="{local("events/")}#{slug}">{label}の記録</a>')
            html += '</ul>'
        sections.append(html + '</section>')
    return ''.join(sections), {path: '<p class="meta">' + ' · '.join(items) + '</p>'
                               for path, items in links.items()}


def breadcrumb(url, title, parent, parent_url, home):
    items = [('ホーム', home), (parent, parent_url), (title, url)]
    return {'@type': 'BreadcrumbList', '@id': url + '#breadcrumb', 'itemListElement': [
        {'@type': 'ListItem', 'position': pos, 'name': name, 'item': href}
        for pos, (name, href) in enumerate(items, 1)
    ]}
