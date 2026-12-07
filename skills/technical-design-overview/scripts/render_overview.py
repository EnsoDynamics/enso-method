#!/usr/bin/env python3
"""Build a standalone, source-traceable technical design overview. Standard library only."""
import argparse
import hashlib
import html
import json
import re
from pathlib import Path
from urllib.parse import urlsplit, quote

SKILL = Path(__file__).resolve().parents[1]
TEMPLATE = SKILL / 'assets' / 'technical-design-overview.html'

KINDS = {
    'new-application': 'New application',
    'new-part': 'New part of an existing application',
    'change': 'Change to an existing application',
}
VERBS = ('reads', 'writes', 'reads and writes', 'calls', 'starts')
# Every one of these is on the page, as entries or as one line saying why there are none.
SECTIONS = {
    'flows': ('how-it-works', 'How it works', 'What starts the new work, what runs, and what each step does to what.'),
    'data': ('data', 'Where data lives', 'Each store this work adds or changes, and the names it introduces.'),
    'interfaces': ('interfaces', 'Interfaces', 'What other code, people or systems call, by name.'),
    'runs': ('runs', 'What runs', 'Each thing this adds to run, what it costs and how a failure is seen.'),
    'decisions': ('decisions', 'Expensive to change', 'The choices that cost real work to undo once this is built.'),
}
REQUIRED = {
    'flows': ('id', 'title', 'result'),
    'data': ('id', 'store', 'what', 'holds', 'why'),
    'interfaces': ('name', 'kind', 'purpose'),
    'runs': ('id', 'name', 'what', 'when', 'cost', 'watch'),
    'decisions': ('choice', 'because', 'cost_to_change'),
}
# The reason for a store is in the design; here it is a clause, and "House standard" is a whole answer.
WHY_LIMIT = 20
READING_SPEED = 200
SLUG = '[a-z][a-z0-9-]*'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def esc(value):
    return html.escape(str(value), quote=True)


def json_safe(value):
    return json.dumps(value, ensure_ascii=True).replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')


def authoring_digest(data):
    # Hash the authoring content, not the HTML containing its own manifest.
    return digest(json.dumps(data, sort_keys=True, ensure_ascii=True).encode())


def embedded_json(text, ident):
    blocks = re.findall(r'<script\b[^>]*\bid="' + re.escape(ident) + r'"[^>]*>(.*?)</script>', text, re.S)
    if len(blocks) != 1:
        raise ValueError(f'Expected exactly one embedded {ident} block')
    return json.loads(blocks[0])


def load_authoring(path):
    text = path.read_text()
    if path.suffix.lower() in ('.html', '.htm'):
        return embedded_json(text, 'authoring-data')
    if path.suffix.lower() == '.json':
        return json.loads(text)
    raise ValueError('Authoring input must be an overview HTML file or temporary JSON file')


def entries(data, key):
    return data[key] if isinstance(data.get(key), list) else []


def need(item, fields, where):
    for field in fields:
        if not isinstance(item.get(field), str) or not item[field].strip():
            raise ValueError(f'{where} needs {field}')


def records(item, fields, where):
    """An optional list of objects is a list of objects, so a slip is refused here and not as a traceback."""
    for field in fields:
        if not isinstance(item.get(field, []), list) or not all(isinstance(entry, dict) for entry in item.get(field, [])):
            raise ValueError(f'{where}: {field} is a list of objects')


def check_refs(refs, sources, where):
    for ref in refs:
        if ref.get('source') not in sources:
            raise ValueError(f'{where} cites an unknown source: {ref.get("source")}')
        need(ref, ('label',), f'A reference in {where}')


def slug(text):
    return re.sub(r'[^a-z0-9]+', '-', text.lower()).strip('-')


def parts(data):
    """Every named thing a step can run in or touch: what this design adds to run, its stores, and what it uses.

    A step names a part by id, so the page can say what each one is and link to where it is described.
    """
    found = {}
    for item in entries(data, 'runs'):
        found[item['id']] = {'name': item['name'], 'what': item['what'], 'tone': 'internal', 'new': True}
    for item in entries(data, 'data'):
        found[item['id']] = {'name': item['store'], 'what': item['what'], 'tone': 'store', 'new': True,
                             'entities': [entity['name'] for entity in item.get('entities', [])]}
    for item in entries(data, 'uses'):
        found[item['id']] = {'name': item['name'], 'what': item['what'], 'tone': 'external' if item.get('outside', False) else 'internal',
                             'new': 'change' in item, 'paid': item.get('paid', False)}
    return found


def validate_flow(flow, data, flow_ids, known, stores):
    where = f'Flow "{flow["id"]}"'
    if not re.fullmatch(SLUG, flow['id']):
        raise ValueError('Flow IDs must be lowercase slugs')
    trigger = flow.get('trigger') if isinstance(flow.get('trigger'), dict) else {}
    # A trigger is drawn as a box: its short name, the mechanism it is, and the part it starts.
    need(trigger, ('when', 'how', 'short', 'what', 'starts'), f'{where} trigger')
    if trigger['starts'] not in known:
        raise ValueError(f'{where} trigger starts an unknown part: {trigger["starts"]}')
    steps = flow.get('steps')
    if not isinstance(steps, list) or not steps:
        raise ValueError(f'{where} needs steps')
    previous_existing = False
    for number, step in enumerate(steps, 1):
        at = f'{where} step {number}'
        need(step if isinstance(step, dict) else {}, ('text', 'by'), at)
        if step['by'] not in known:
            raise ValueError(f'{at} is done by an unknown part: {step["by"]}. Name a part from runs, data or uses by its id')
        existing = step.get('existing', False)
        if not isinstance(existing, bool):
            raise ValueError(f'{at}: existing is true or false')
        records(step, ('touches', 'branches', 'refs'), at)
        if existing and data['kind'] == 'new-application':
            raise ValueError(f'{at} is marked existing, but a new application has nothing existing to anchor to')
        if existing and previous_existing:
            raise ValueError(f'{at} is the second existing step in a row: an existing step only anchors a change, it never retells the flow already built')
        previous_existing = existing
        for touch in step.get('touches', []):
            if touch.get('verb') not in VERBS:
                raise ValueError(f'A touch in {at} needs verb: {", ".join(VERBS)}')
            if touch.get('part') not in known:
                raise ValueError(f'A touch in {at} names an unknown part: {touch.get("part")}. Name a part from runs, data or uses by its id')
            # "Writes Postgres" leaves the reader asking what; a touch on a store names what is read or written.
            if 'item' in touch or touch['part'] in stores:
                need(touch, ('item',), f'A touch in {at} on {touch["part"]}, naming what it {touch["verb"]} there,')
        for branch in step.get('branches', []):
            need(branch, ('when', 'then'), f'A branch in {at}')
        if 'starts' in step and (step['starts'] not in flow_ids or step['starts'] == flow['id']):
            raise ValueError(f'{at} starts an unknown flow: {step["starts"]}')
        check_refs(step.get('refs', []), data['sources'], at)
    if all(step.get('existing', False) for step in steps):
        raise ValueError(f'{where} has only existing steps: it shows nothing this design adds or changes')


def validate(data, root):
    need(data, ('title', 'summary', 'date'), 'The overview')
    if data.get('kind') not in KINDS:
        raise ValueError(f'kind must be one of: {", ".join(KINDS)}')
    if data['kind'] != 'new-application':
        need(data, ('context',), 'An overview of work on an existing application')
    sources = data.get('sources') or {}
    if 'design' not in sources:
        raise ValueError('sources needs "design": the technical design this overview is made from')
    for key, source in sources.items():
        need(source if isinstance(source, dict) else {}, ('path', 'label'), f'Source "{key}"')
        path = Path(source['path'])
        if path.is_absolute() or not (root / path).resolve().is_relative_to(root.resolve()):
            raise ValueError('Source paths must stay inside the repository')
        if not (root / path).is_file():
            raise ValueError(f'Source file not found: {source["path"]}')
        # A repository with no host has no page to link; its sections are then named without a link.
        if 'url' in source and (not isinstance(source['url'], str) or urlsplit(source['url']).scheme != 'https' or not urlsplit(source['url']).netloc):
            raise ValueError('A source url is an HTTPS address; leave it out when the repository has no host')
    for key, (_, title, _) in SECTIONS.items():
        value = data.get(key)
        empty = isinstance(value, dict) and set(value) == {'none'} and isinstance(value['none'], str) and value['none'].strip()
        if not empty and not (isinstance(value, list) and value and all(isinstance(item, dict) for item in value)):
            raise ValueError(f'"{key}" ({title}) needs entries, or {{"none": "why there are none"}}: no section is left off the page')
        for item in entries(data, key):
            where = f'An entry in "{key}"'
            need(item, REQUIRED[key], where)
            records(item, ('refs', 'entities'), where)
            if 'change' in item or any('change' in entity for entity in item.get('entities', [])):
                if data['kind'] == 'new-application':
                    raise ValueError(f'{where} is marked as a change, but everything in a new application is new')
            if not item.get('refs'):
                raise ValueError(f'{where} needs a reference to the design section it comes from')
            check_refs(item['refs'], sources, where)
    if not isinstance(data.get('uses', []), list) or not all(isinstance(item, dict) for item in data.get('uses', [])):
        raise ValueError('uses is a list of objects')
    for item in entries(data, 'uses'):
        need(item, ('id', 'name', 'what'), 'An entry in "uses"')
        if not isinstance(item.get('outside', False), bool) or not isinstance(item.get('paid', False), bool):
            raise ValueError(f'uses "{item["id"]}": outside and paid are true or false')
        if 'change' in item:
            need(item, ('change',), f'uses "{item["id"]}"')
            if data['kind'] == 'new-application':
                raise ValueError(f'uses "{item["id"]}" is marked as a change, but a new application changes nothing already there')
    part_ids = [item['id'] for key in ('runs', 'data', 'uses') for item in entries(data, key)]
    if not all(re.fullmatch(SLUG, ident) for ident in part_ids):
        raise ValueError('Part IDs (in runs, data and uses) must be lowercase slugs')
    if len(part_ids) != len(set(part_ids)):
        raise ValueError('Duplicate part IDs are not allowed across runs, data and uses')
    flow_ids = [flow['id'] for flow in entries(data, 'flows')]
    if len(flow_ids) != len(set(flow_ids)):
        raise ValueError('Duplicate flow IDs are not allowed')
    for flow in entries(data, 'flows'):
        validate_flow(flow, data, flow_ids, set(part_ids), {item['id'] for item in entries(data, 'data')})
    named = {step['by'] for flow in entries(data, 'flows') for step in flow['steps']}
    named |= {touch['part'] for flow in entries(data, 'flows') for step in flow['steps'] for touch in step.get('touches', [])}
    named |= {flow['trigger']['starts'] for flow in entries(data, 'flows')}
    unused = [item['id'] for item in entries(data, 'uses') if item['id'] not in named]
    if unused:
        raise ValueError(f'uses lists parts no flow touches: {unused}')
    for store in entries(data, 'data'):
        if len(store['why'].split()) > WHY_LIMIT:
            raise ValueError(f'The reason for {store["store"]} runs to {len(store["why"].split())} words; keep it to {WHY_LIMIT}. "House standard" is a whole answer, and the full reasoning stays in the design')
        for entity in store.get('entities', []):
            need(entity, ('name', 'purpose'), f'An entity in {store["store"]}')
            records(entity, ('fields',), f'Entity {entity["name"]}')
            for field in entity.get('fields', []):
                need(field, ('name', 'meaning'), f'A field of {entity["name"]}')
    stack = data.get('stack') or {}
    need(stack, ('standard',), 'stack')
    records(stack, ('departures',), 'stack')
    for departure in stack.get('departures', []):
        need(departure, ('what', 'because'), 'A stack departure')
    review = data.get('review') or {}
    need(review, ('verdict',), 'review')
    for key in ('changes', 'questions', 'open_questions'):
        if not isinstance(review.get(key, []), list) or not all(isinstance(text, str) and text.strip() for text in review.get(key, [])):
            raise ValueError(f'review.{key} is a list of plain statements')
    if not isinstance(review.get('not_verified', ''), str):
        raise ValueError('review.not_verified is one plain statement')


def manifest(data, root):
    return {
        'sources': {s['path']: digest((root / s['path']).read_bytes()) for s in data['sources'].values()},
        'editorial': authoring_digest(data),
        'template': digest(TEMPLATE.read_bytes()),
        'renderer': digest(Path(__file__).read_bytes()),
    }


def visible_text(data):
    """Everything a reader sees with the expanders closed; SKILL.md sets the reading-time target."""
    review, stack, registry = data['review'], data['stack'], parts(data)
    text = [data['title'], data['summary'], data.get('context', ''), stack['standard'], review['verdict'], review.get('not_verified', '')]
    text += [value for departure in stack.get('departures', []) for value in (departure['what'], departure['because'])]
    text += [line for key in ('changes', 'questions', 'open_questions') for line in review.get(key, [])]
    text += [data[key]['none'] for key in SECTIONS if isinstance(data[key], dict)]
    text += [f'{item["name"]} {item["what"]} {item.get("change", "")}' for item in entries(data, 'uses')]
    for flow in entries(data, 'flows'):
        text += [flow['title'], flow['result']] + [flow['trigger'][field] for field in ('short', 'what', 'when', 'how')]
        for step in flow['steps']:
            text += [step['text']]
            text += [touch_words(touch, registry) for touch in step.get('touches', [])]
            text += [f'{branch["when"]} {branch["then"]}' for branch in step.get('branches', [])]
    for store in entries(data, 'data'):
        text += [store['store'], store['what'], store['holds'], store['why'], store.get('cost', ''), store.get('change', '')]
        for entity in store.get('entities', []):
            text += [entity['name'], entity['purpose'], entity.get('change', '')]
            text += [f'{field["name"]} {field["meaning"]}' for field in entity.get('fields', [])]
    for item in entries(data, 'interfaces'):
        text += [item['name'], item['kind'], item['purpose'], item.get('change', '')]
    for item in entries(data, 'runs'):
        text += [item[field] for field in ('name', 'what', 'when', 'cost', 'watch')] + [item.get('change', '')]
    for item in entries(data, 'decisions'):
        text += [item[field] for field in REQUIRED['decisions']]
    return ' '.join(text)


def step_words(data):
    return [len(step['text'].split()) for flow in entries(data, 'flows') for step in flow['steps']]


def refs_markup(refs, sources):
    links = []
    for ref in refs:
        url = sources[ref['source']].get('url')
        if not url:
            links.append(esc(ref['label']))
            continue
        if ref.get('anchor'):
            url += '#' + quote(ref['anchor'], safe='-._~')
        # A link into a later design that changed this one says which design it goes to.
        other = '' if ref['source'] == 'design' else f' ({esc(sources[ref["source"]]["label"])})'
        links.append(f'<a href="{esc(url)}" target="_blank" rel="noopener">{esc(ref["label"])}</a>{other}')
    return '<span class="source-links">In the design: ' + ' · '.join(links) + '</span>' if links else ''


def change_markup(item):
    """An entry is new unless it says what changes about something already there."""
    if not item.get('change'):
        return '', ''
    return '<span class="changed">Changed</span>', f'<p class="change-note"><strong>What changes:</strong> {esc(item["change"])}</p>'


def touch_label(touch, registry):
    """What a touch names and what that is: an item is placed in its store, a part is followed by its kind."""
    part = registry[touch['part']]
    return (touch['item'], part['name']) if touch.get('item') else (part['name'], part['what'])


def touch_words(touch, registry):
    return ' '.join((touch['verb'], *touch_label(touch, registry)))


def touch_anchor(touch, registry):
    """The entity a touched item belongs to, when Where data lives describes it; otherwise the part itself."""
    item = touch.get('item', '')
    for entity in registry[touch['part']].get('entities', []):
        if item == entity or item.startswith(entity + '.'):
            return f'item-{touch["part"]}-{slug(entity)}'
    return 'part-' + touch['part']


def touch_markup(touch, registry):
    part = registry[touch['part']]
    named, kind = touch_label(touch, registry)
    paid = '<span class="paid">paid</span>' if part.get('paid') else ''
    return (f'<a class="chip {part["tone"]}" href="#{esc(touch_anchor(touch, registry))}">{esc(touch["verb"])} <b>{esc(named)}</b>'
            f'<span class="chip-kind">{esc(kind)}</span>{paid}</a>')


def node(name, what, style, href=''):
    """A box: what the thing is called and what kind of thing it is."""
    tag, link = ('a', f' href="#{esc(href)}"') if href else ('div', '')
    return f'<{tag} class="node {style}"{link}><b>{esc(name)}</b><span>{esc(what)}</span></{tag}>'


def runner(ident, registry):
    part = registry[ident]
    return node(part['name'], part['what'], 'runner ' + ('new' if part['new'] else 'old'), 'part-' + ident)


ARROW = '<span class="map-arrow" aria-hidden="true"></span>'


def flow_markup(flow, titles, sources, registry):
    """One flow, drawn in the order it happens: what starts it, what runs, then each step beside what it reads, writes or calls."""
    trigger, steps, doing = flow['trigger'], [], flow['trigger']['starts']
    for step in flow['steps']:
        # A step done by a different part than the one before it is a handover, and the reader is shown it.
        if step['by'] != doing:
            doing = step['by']
            steps.append(f'<li class="handoff"><span class="label">Then, in</span>{runner(doing, registry)}</li>')
        existing = step.get('existing', False)
        tag = '<span class="tag">already there</span>' if existing else ''
        touches = ''.join(touch_markup(touch, registry) for touch in step.get('touches', []))
        touches = f'<div class="step-touches">{touches}</div>' if touches else ''
        branches = ''.join(f'<li><strong>{esc(branch["when"])}:</strong> {esc(branch["then"])}</li>' for branch in step.get('branches', []))
        branches = f'<ul class="branches">{branches}</ul>' if branches else ''
        starts = f'<p class="next-flow">Starts <a href="#flow-{esc(step["starts"])}">{esc(titles[step["starts"]])}</a></p>' if step.get('starts') else ''
        steps.append(f'<li class="step{" existing" if existing else ""}"><div class="step-main"><div class="step-text">{esc(step["text"])}{tag}</div>{branches}{starts}</div>{touches}</li>')
    return (f'<article class="card flow" id="flow-{esc(flow["id"])}"><h3>{esc(flow["title"])}</h3>'
            f'<div class="flow-head">{node(trigger["short"], trigger["what"], "starter")}{ARROW}{runner(trigger["starts"], registry)}</div>'
            f'<div class="trigger"><p class="when"><span class="label">Starts when</span> {esc(trigger["when"])}</p><p class="how">{esc(trigger["how"])}</p></div>'
            f'<ol class="steps">{"".join(steps)}</ol><p class="result"><strong>Ends with:</strong> {esc(flow["result"])}</p>{refs_markup(flow["refs"], sources)}</article>')


def map_markup(data, registry):
    """The picture that opens How it works: one row for each flow, read left to right in the order things happen.

    What starts it, what runs, what comes of it. Nothing is gathered across steps here: a list of everything a job
    touches, with its order and its reasons stripped off, reads as a sequence and is not one.
    """
    flows = entries(data, 'flows')
    if not flows:
        return ''
    titles = {flow['id']: flow['title'] for flow in flows}
    rows = []
    for flow in flows:
        trigger = flow['trigger']
        then = [step['starts'] for step in flow['steps'] if step.get('starts')]
        then = ('<span class="then">Then starts ' + ', '.join(f'<a href="#flow-{esc(ident)}">{esc(titles[ident])}</a>' for ident in dict.fromkeys(then)) + '</span>') if then else ''
        rows.append(f'<div class="map-row">{node(trigger["short"], trigger["what"], "starter")}{ARROW}{runner(trigger["starts"], registry)}{ARROW}'
                    f'<div class="outcome"><a href="#flow-{esc(flow["id"])}">{esc(flow["title"])}</a><span>{esc(flow["result"])}</span>{then}</div></div>')
    listed = ''.join(f'<li id="part-{esc(item["id"])}"><b>{esc(item["name"])}</b> {esc(item["what"])}'
                     + ('<span class="paid">paid</span>' if item.get('paid') else '')
                     + (f' <span class="changed">Changed</span> {esc(item["change"])}' if item.get('change') else '') + '</li>' for item in entries(data, 'uses'))
    also = f'<div class="uses"><p class="label">Outside services and existing parts it uses</p><ul>{listed}</ul></div>' if listed else ''
    return ('<article class="card map"><div class="map-head" aria-hidden="true"><span>What starts it</span><span></span><span>What runs</span><span></span><span>What comes of it</span></div>'
            f'{"".join(rows)}'
            '<p class="map-key"><span class="key-box new"></span>added or changed by this design <span class="key-box old"></span>already there</p>'
            f'{also}</article>')


def store_markup(store, sources):
    badge, note = change_markup(store)
    # A store whose entities name no fields gets no empty column.
    with_fields = any(entity.get('fields') for entity in store.get('entities', []))
    rows = []
    for entity in store.get('entities', []):
        entity_badge, entity_note = change_markup(entity)
        fields = ''.join(f'<li><code>{esc(field["name"])}</code> {esc(field["meaning"])}</li>' for field in entity.get('fields', []))
        keyed = f'<td><ul>{fields}</ul></td>' if with_fields else ''
        rows.append(f'<tr id="item-{esc(store["id"])}-{esc(slug(entity["name"]))}"><td><code>{esc(entity["name"])}</code>{entity_badge}</td><td>{esc(entity["purpose"])}{entity_note}</td>{keyed}</tr>')
    heading = '<th>Key fields</th>' if with_fields else ''
    cost = f'<dt>Costs</dt><dd>{esc(store["cost"])}</dd>' if store.get('cost') else ''
    table = (f'<table class="entities"><thead><tr><th>Name</th><th>What it is</th>{heading}</tr></thead><tbody>' + ''.join(rows) + '</tbody></table>') if rows else ''
    return (f'<article class="card store" id="part-{esc(store["id"])}"><h3>{esc(store["store"])}<span class="badge">{esc(store["what"])}</span>{badge}</h3>'
            f'<dl class="facts"><dt>Holds</dt><dd>{esc(store["holds"])}</dd><dt>Why here</dt><dd>{esc(store["why"])}</dd>{cost}</dl>{note}{table}{refs_markup(store["refs"], sources)}</article>')


def interface_markup(item, sources):
    badge, note = change_markup(item)
    shape = f'<details><summary>Shape</summary><pre>{esc(item["shape"])}</pre></details>' if item.get('shape') else ''
    return (f'<article class="card interface"><h3><code>{esc(item["name"])}</code><span class="badge">{esc(item["kind"])}</span>{badge}</h3>'
            f'<p>{esc(item["purpose"])}</p>{note}{shape}{refs_markup(item["refs"], sources)}</article>')


def run_markup(item, sources):
    badge, note = change_markup(item)
    return (f'<article class="card run" id="part-{esc(item["id"])}"><h3><code>{esc(item["name"])}</code><span class="badge">{esc(item["what"])}</span>{badge}</h3>'
            f'<dl class="facts"><dt>Runs</dt><dd>{esc(item["when"])}</dd><dt>Costs</dt><dd>{esc(item["cost"])}</dd><dt>If it fails</dt><dd>{esc(item["watch"])}</dd></dl>{note}{refs_markup(item["refs"], sources)}</article>')


def decision_markup(item, sources):
    return (f'<article class="card decision"><h3>{esc(item["choice"])}</h3>'
            f'<dl class="facts"><dt>Because</dt><dd>{esc(item["because"])}</dd><dt>To change later</dt><dd>{esc(item["cost_to_change"])}</dd></dl>{refs_markup(item["refs"], sources)}</article>')


def plain_list(items):
    return '<ul class="plain">' + ''.join(f'<li>{esc(text)}</li>' for text in items) + '</ul>'


def render(data, root):
    validate(data, root)
    proof = manifest(data, root)
    version = digest(json.dumps(proof, sort_keys=True).encode())[:12]
    sources = data['sources']
    registry = parts(data)
    titles = {flow['id']: flow['title'] for flow in entries(data, 'flows')}
    builders = {
        'flows': lambda item: flow_markup(item, titles, sources, registry),
        'data': lambda item: store_markup(item, sources),
        'interfaces': lambda item: interface_markup(item, sources),
        'runs': lambda item: run_markup(item, sources),
        'decisions': lambda item: decision_markup(item, sources),
    }
    navigation, sections = [], []

    def block(ident, title, intro, body):
        number = len(sections) + 1
        navigation.append(f'<a href="#{ident}"><span class="nav-number">{number:02}</span><span>{esc(title)}</span></a>')
        sections.append(f'<section class="block" id="{ident}"><header class="section-heading"><span class="eyebrow">{number:02} / SECTION</span><h2>{esc(title)}</h2><p>{esc(intro)}</p></header>{body}</section>')

    for key, (ident, title, intro) in SECTIONS.items():
        items = entries(data, key)
        body = ''.join(builders[key](item) for item in items) if items else f'<p class="none">{esc(data[key]["none"])}</p>'
        block(ident, title, intro, (map_markup(data, registry) if key == 'flows' else '') + body)
    stack = data['stack']
    departures = stack.get('departures', [])
    departed = ('<h3 id="stack-departures">Departures</h3>' + plain_list(f'{d["what"]}: {d["because"]}' for d in departures)) if departures else '<h3>Departures</h3><p>None.</p>'
    block('stack', 'Technology', 'What it is built on, and where it leaves the standard it follows.',
          f'<article class="card stack"><p>{esc(stack["standard"])}</p>{departed}</article>')
    review = data['review']
    pieces = [f'<p class="verdict">{esc(review["verdict"])}</p>']
    for key, heading in (('questions', 'Questions for you'), ('changes', 'What the review changed'), ('open_questions', 'Still open in the design')):
        if review.get(key):
            pieces.append(f'<h3 id="review-{key}">{heading}</h3>{plain_list(review[key])}')
    if review.get('not_verified'):
        pieces.append(f'<h3>Not verified</h3><p>{esc(review["not_verified"])}</p>')
    block('review', 'From the design review', 'What the senior review of this design concluded.', f'<article class="card review">{"".join(pieces)}</article>')
    # The two things a reader looks for first are announced under the title.
    flags = []
    if departures:
        flags.append(f'<a href="#stack-departures">{len(departures)} departure{"s" if len(departures) != 1 else ""} from the standard</a>')
    count = len(review.get('questions', []))
    if count:
        flags.append(f'<a href="#review-questions">The design review left {count} question{"s" if count != 1 else ""} for you</a>')
    asks = f'<p class="asks">{" ".join(flags)}</p>' if flags else ''
    scope = f'<span class="kind">{KINDS[data["kind"]]}</span>{esc(data.get("context", ""))}'
    source_links = ' · '.join(f'<a href="{esc(s["url"])}" target="_blank" rel="noopener">{esc(s["label"])}</a>' if s.get('url') else f'{esc(s["label"])} (<code>{esc(s["path"])}</code>)'
                              for s in sources.values())
    replacements = {'TITLE': esc(data['title']), 'SUMMARY': esc(data['summary']), 'SCOPE': scope, 'ASKS': asks, 'DATE': esc(data['date']), 'VERSION': version,
                    'NAV': ''.join(navigation), 'SECTIONS': ''.join(sections), 'SOURCE_LINKS': source_links, 'MANIFEST': json_safe(proof), 'AUTHORING': json_safe(data)}
    # One pass: authored text must never become another template substitution.
    return re.sub(r'@@([A-Z_]+)@@', lambda m: replacements[m[1]], TEMPLATE.read_text())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo-root', required=True, type=Path)
    parser.add_argument('--input', required=True, type=Path, help='Existing overview HTML, or temporary authoring JSON for its first build')
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    try:
        build(args)
    except (ValueError, OSError) as error:
        raise SystemExit(f'Refused: {error}')


def build(args):
    data = load_authoring(args.input)
    validate(data, args.repo_root)
    if args.check:
        output = args.output.read_text()
        if authoring_digest(embedded_json(output, 'authoring-data')) != authoring_digest(data):
            raise SystemExit('STALE: embedded authoring data differs from the input; rebuild.')
        if embedded_json(output, 'source-manifest') != manifest(data, args.repo_root):
            raise SystemExit('STALE: the design, the authoring input or the rendering assets changed; rebuild.')
        print('Freshness OK: the current design and rendering assets match this snapshot.')
        return
    output = render(data, args.repo_root)
    args.output.write_text(output)
    words = len(visible_text(data).split())
    steps = step_words(data)
    absent = [SECTIONS[key][1] for key in SECTIONS if isinstance(data[key], dict)]
    print(f'Built {args.output.name}: {len(output.encode())} bytes; {words} visible words, about {max(1, round(words / READING_SPEED))} min to read; '
          f'{len(entries(data, "flows"))} flows, {len(steps)} steps, longest step {max(steps, default=0)} words; '
          f'{len(entries(data, "decisions"))} decisions; {len(data["review"].get("questions", []))} questions for the reader; '
          f'sections with nothing new: {", ".join(absent) or "none"}.')


if __name__ == '__main__':
    main()
