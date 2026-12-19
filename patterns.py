"""Static knitting and crochet records. Only personal progress lives in the browser."""
import hashlib
import json
import re
import warnings
from datetime import date
from html import escape

from gallery import load_entries

STATUSES = ('制作予定', '未検証', '制作中', '制作確認済み', '要改善', '編み図未登録')
FILTERS = dict(method='編み方', category='分類', season='季節・行事', techniques='技法',
               status='制作状態', duration='制作時間', total='総目数')


def positive(value):
    if type(value) is not int or value < 1:
        raise ValueError(f'正の整数が必要です: {value}')


def identifier(value, seen):
    if not re.fullmatch('[a-z0-9]+(?:-[a-z0-9]+)*', value) or value in seen:
        raise ValueError(f'不正または重複したID: {value}')
    seen.add(value)


def count(step):
    rows = step.get('rows', 1)
    positive(rows)
    if step.get('stitches') is None:
        return None
    positive(step['stitches'])
    return rows * step['stitches']


def validate(p, ids, slugs, photos):
    identifier(p['id'], ids)
    identifier(p['slug'], slugs)
    positive(p['version'])
    if not p['title'].strip() or p['status'] not in STATUSES:
        raise ValueError('作品名または制作状態が不正です')
    for flag in ('ai', 'approximate'):
        if flag in p and type(p[flag]) is not bool:
            raise ValueError(flag)
    if 'minutes' in p:
        positive(p['minutes'])
    for key in ('planned', 'created', 'updated'):
        if p.get(key):
            date.fromisoformat(p[key])
    for key in ('tags', 'techniques', 'galleryIds'):
        values = p.get(key, [])
        if not isinstance(values, list) or any(not isinstance(v, str) or not v for v in values) or len(set(values)) != len(values):
            raise ValueError(key)
    for gid in p.get('galleryIds', []):
        if not re.fullmatch(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}', gid):
            raise ValueError(f'ギャラリーIDが不正です: {gid}')
        if gid not in photos:
            # A deletion in the independent posting service must still deploy.
            warnings.warn(f'{p["slug"]}: 手仕事の投稿がありません: {gid}')
    versions = set()
    for rev in p.get('history', []):
        positive(rev['version'])
        date.fromisoformat(rev['date'])
        if rev['version'] in versions or rev['version'] > p['version'] or not rev['change']:
            raise ValueError('改訂履歴が不正です')
        versions.add(rev['version'])
    groups = p.get('groups', [])
    if p['status'] in ('制作予定', '編み図未登録') and groups:
        raise ValueError('工程に合わせて制作状態を更新してください')
    seen = set()
    for group in groups:
        if not group['name'] or not group['steps']:
            raise ValueError('空の工程グループです')
        for step in group['steps']:
            identifier(step['id'], seen)
            if not step['text'].strip():
                raise ValueError('編み方がありません')
            row = str(step.get('row', ''))
            span = re.fullmatch(r'(\d+)\s*[〜～~-]\s*(\d+)', row)
            if span and step.get('rows') != int(span[2]) - int(span[1]) + 1:
                raise ValueError(f'段の範囲とrowsが一致しません: {row}')
            count(step)


def summary(steps):
    counts = [count(s) for s in steps]
    if not counts or all(c is None for c in counts):
        return '未集計'
    return f'{sum(c or 0 for c in counts)}目' + ('＋未集計あり' if None in counts else '')


def progress_digest(groups):
    # Wording for the compact view must not invalidate saved checklists.
    original = []
    for group in groups:
        data = {k: v for k, v in group.items() if k not in ('tip', 'shortName')}
        data['steps'] = [{k: v for k, v in step.items() if k != 'short'} for step in group['steps']]
        original.append(data)
    return hashlib.sha256(json.dumps(original, sort_keys=True).encode()).hexdigest()


def complete_total(steps):
    return bool(steps) and all(count(step) is not None for step in steps)


def row_labels(steps):
    rows = [str(s.get('row', '—')) for s in steps]
    if len(rows) > 1 and rows[0] in ('鎖', '作り鎖'):
        rows[0] = '作り鎖'
        # Older records counted the foundation chain as row 1.
        if rows[1] == '2':
            for i in range(1, len(rows)):
                if rows[i] != str(i + 1):
                    break
                rows[i] = str(i)
    return rows


def worksheet(p, steps):
    groups = p['groups']
    digest = progress_digest(groups)
    key = f'sawamoto:patterns:{p["id"]}:{p["version"]}:{digest}'
    html = f"""<section id="steps" aria-label="工程表" data-key="{key}">
    <div class="progress" hidden><output aria-live="polite"></output>
    <button type="button">リセット</button></div><small role="alert"></small>"""
    for group in groups:
        name = escape(group.get('shortName', group['name']))
        tip = f'<small>{escape(group["tip"])}</small>' if group.get('tip') else ''
        html += f"""<table><caption>{name}{tip}</caption>
        <thead><tr><th>完了</th><th>段</th><th>編み方</th><th>目数</th></tr></thead><tbody>"""
        for step, label_row in zip(group['steps'], row_labels(group['steps'])):
            n = count(step)
            row = escape(label_row)
            text = escape(step.get('short', step['text']))
            if step.get('rows', 1) > 1:
                text += f'（{step["rows"]}段' + (f' × {step["stitches"]}目' if n else '') + '）'
            label = f'{name} {row} {text} ' + (f'{n}目 ' if n else '') + '完了'
            html += f"""<tr><td><label><input type="checkbox" disabled aria-label="{label}"
            value="{step['id']}" data-count="{n or ''}"></label></td><th scope="row">{row}</th>
            <td>{text}</td><td>{n or '—'}</td></tr>"""
        html += '</tbody></table>'
    if complete_total(steps):
        html += f'<p class="total">総目数　{summary(steps)}</p>'
    return html + '</section>'


def filters(records):
    html = '<div class="filters" hidden><label>検索<input type="search" placeholder="作品名・タグなど"></label>'
    for key, label in FILTERS.items():
        options = sorted({v for r in records for v in r[key]})
        if options:
            html += f'<label>{label}<select name="{key}"><option value="">すべて</option>'
            html += ''.join(f'<option>{escape(v)}</option>' for v in options) + '</select></label>'
    return html + '<button type="button">条件をクリア</button><output role="status"></output></div>'


def materials(p):
    values = [p[k] for k in ('yarn', 'thickness', 'material', 'color', 'needles') if p.get(k)]
    return ' / '.join(escape(v) for v in values)


def gallery_links(p, photos, backlinks, local, origin, url, title):
    image = href = ''
    entity = None
    for gid in p.get('galleryIds', []):
        if gid not in photos:
            continue
        item = photos[gid]
        backlinks.setdefault(gid, []).append((url, p['title']))
        if not image:
            href = local('gallery/handwork/') + '#work-' + gid
            src = local(item['photos'][0])
            label = escape(p.get('photoLabel', '完成写真'))
            image = f'<img src="{src}" loading="lazy" alt="{title}の{label}">'
            if p.get('photoLabel'):
                image += f'<small>写真は{label}です。</small>'
            entity = {'@type': 'CreativeWork', '@id': origin + url + '#pattern',
                      'name': p['title'], 'image': origin + src}
    return image, href, entity


def render_patterns(content, write, page, local, origin):
    photos = {i['id']: i for i in load_entries(content) if i['kind'] == 'handwork'}
    ids, slugs = set(), {'plans'}
    records, cards, plans = [], [], []
    backlinks = {}
    root = local('patterns/')
    back = f'<a class="back" href="{root}">← 編み図一覧</a>'
    for file in sorted((content / 'patterns').glob('*.json')):
        p = json.loads(file.read_text(encoding='utf-8'))
        try:
            validate(p, ids, slugs, photos)
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f'{file}: {exc}') from exc
        path = f'patterns/{p["slug"]}/'
        url = local(path)
        title = escape(p['title'])
        status = p['status']
        target = url + '#steps' if p.get('groups') else url
        link = f'<a href="{target}">{title}</a>'
        if p.get('planned') or status == '制作予定':
            day = p.get('planned', '未定')
            plans.append((day, f'<li>{day}　{link if status != "制作予定" else title}　{escape(p.get("season",""))}　{status}</li>'))
        if status == '制作予定':
            continue
        steps = [s for g in p.get('groups', []) for s in g['steps']]
        duration = (('約' if p.get('approximate') else '') + str(p['minutes']) + '分') if p.get('minutes') else ''
        record = {k: [p[k]] if p.get(k) else [] for k in ('method', 'category', 'season', 'status')}
        record.update(techniques=p.get('techniques', []), duration=[duration] if duration else [],
                      total=[summary(steps)] if complete_total(steps) else [])
        records.append(record)
        meta = ' · '.join(escape(v) for values in record.values() for v in values)
        tags = ' '.join('#' + escape(t) for t in p.get('tags', []))
        image, href, entity = gallery_links(p, photos, backlinks, local, origin, url, title)
        data = escape(json.dumps(record, ensure_ascii=False))
        card = f"""<article data-filter="{data}"><a href="{url}">{image}<h2>{title}</h2></a>
        <div>{meta}</div><small>{tags}</small></article>"""
        cards.append((not bool(steps), card))
        badge = '<small>未検証</small>' if status == '未検証' else ''
        photo = f'<a class="photo" href="{href}">{image}</a>' if image else ''
        body = (f'<div class="patterns pattern-detail">{back}<div class="intro">{photo}'
                f'<h1>{title}{badge}</h1>{materials(p)}</div>')
        if steps:
            body += worksheet(p, steps)
        else:
            body += '<p>工程表はまだ登録されていません。</p>'
        finish = p.get('shortFinish') or p.get('finish')
        if finish:
            body += f'<p class="finish"><strong>仕上げ</strong>　{escape(finish)}</p>'
        desc = p['title'] + 'の編み図。' + meta + (f'。全{len(steps)}工程をチェックできます。' if steps else '')
        write(path.rstrip('/'), page(p['title'] + 'の編み図', desc, path, body + '</div>',
                                     indexable=bool(steps), entity=entity))
    listing = ''.join(card for _, card in sorted(cards, key=lambda pair: pair[0]))
    body = f"""<div class="patterns"><p class="kicker">Patterns</p><h1>編み図</h1><p>AIと共同で設計した編み図を含みます。</p>
    <a href="{root}plans/">制作予定を見る →</a>{filters(records)}<div class="catalog">{listing}</div></div>"""
    write('patterns', page('編み図一覧', '澤本の編み図と制作記録。技法や目数で探し、段ごとの進み具合を記録できます。', 'patterns/', body))
    items = ''.join(item for _, item in sorted(plans))
    body = back + '<h1>制作予定</h1><p>日付は目安です。作品名から工程表を開けます。</p>' + (f'<ul>{items}</ul>' if items else '<p>現在、登録されている予定はありません。</p>')
    write('patterns/plans', page('制作予定', '編み物の制作予定を日付順に掲載します。', 'patterns/plans/', body, indexable=False))
    return backlinks
