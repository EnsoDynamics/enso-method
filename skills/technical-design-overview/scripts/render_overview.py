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
    'picture': ('picture', 'The picture', 'The path the new work takes, and which parts are new, changed or already there.'),
    'flows': ('how-it-works', 'How it works', 'The new mechanism step by step: what starts it and what each step does to what.'),
    'data': ('data', 'Where data lives', 'Each store and record this work adds or changes, with its key fields.'),
    'interfaces': ('interfaces', 'Interfaces', 'What other code, people or systems call, by name.'),
    'runs': ('runs', 'What runs', 'Each thing this adds to run, what it costs and how a failure is seen.'),
    'decisions': ('decisions', 'Expensive to change', 'The choices that cost real work to undo once this is built.'),
}
REQUIRED = {
    'picture': ('start', 'stops'),
    'flows': ('id', 'title', 'result'),
    'data': ('id', 'store', 'what'),
    'interfaces': ('name', 'kind', 'purpose'),
    'runs': ('id', 'name', 'what', 'when', 'cost', 'watch'),
    'decisions': ('choice', 'because', 'cost_to_change'),
}
# The reason for a store is in the design; here it is a clause, and "House standard" is a whole answer.
WHY_LIMIT = 20
READING_SPEED = 200
# The page is read at a glance or not at all. These are counts, so going over one means leaving something to the
# design, never saying the same thing in fewer words.
PATH_LIMIT, STOP_LIMIT = 3, 12
DOES_LIMIT, VIA_LIMIT = 20, 12
FLOW_STEP_LIMIT, STEP_LIMIT = 7, 18
STOP_TOUCH_LIMIT, TOUCH_LIMIT, BRANCH_LIMIT = 4, 3, 2
ALSO_LIMIT, ALSO_WORDS = 8, 30
WORD_LIMIT = 1200
STATES = {'new': 'New', 'changed': 'Changed', 'old': 'Already there'}
# What kind of thing a box is, drawn as a small picture so the path is taken in before a word is read. The kinds are
# generic on purpose: a topic is a topic on any cloud or none, and no vendor's artwork is used.
ICONS = {
    'person': '<circle cx="12" cy="8" r="3.6"/><path d="M4.8 20.2c0-4 3.2-7.2 7.2-7.2s7.2 3.2 7.2 7.2"/>',
    'schedule': '<circle cx="12" cy="12" r="8.2"/><path d="M12 7.4V12l3.2 2.1"/>',
    'event': '<path d="M13.2 3 5.4 13.4h5.8L10.4 21l8.2-10.6h-6z"/>',
    'request': '<path d="M3 12h10.6M10 8l4 4-4 4M15.4 4.4h3.2a2 2 0 0 1 2 2v11.2a2 2 0 0 1-2 2h-3.2"/>',
    'agent': '<rect x="4.8" y="8" width="14.4" height="11.6" rx="3"/><path d="M12 8V4.9M9.3 13.2h.01M14.7 13.2h.01M9.8 16.4h4.4"/><circle cx="12" cy="3.9" r="1"/>',
    'program': '<rect x="3" y="4.4" width="18" height="15.2" rx="2.2"/><path d="M7 9.8l3 2.4-3 2.4M12.6 14.8h4.2"/>',
    'app': '<rect x="6.2" y="2.8" width="11.6" height="18.4" rx="2.2"/><path d="M10.6 17.8h2.8"/>',
    'service': '<rect x="3.8" y="4" width="16.4" height="7" rx="1.6"/><rect x="3.8" y="13" width="16.4" height="7" rx="1.6"/><path d="M7.4 7.5h.01M7.4 16.5h.01M11 7.5h5.4M11 16.5h5.4"/>',
    'function': '<path d="M8.6 6.2 3.4 12l5.2 5.8M15.4 6.2l5.2 5.8-5.2 5.8M13.4 4.6l-2.8 14.8"/>',
    'job': '<rect x="3.8" y="3.8" width="16.4" height="16.4" rx="2.2"/><path d="M10 8.4v7.2l6-3.6z"/>',
    'queue': '<rect x="2.8" y="8" width="4.6" height="8" rx="1"/><rect x="9.7" y="8" width="4.6" height="8" rx="1"/><rect x="16.6" y="8" width="4.6" height="8" rx="1"/>',
    'topic': '<circle cx="5" cy="12" r="2.2"/><circle cx="19" cy="5.4" r="1.9"/><circle cx="19" cy="12" r="1.9"/><circle cx="19" cy="18.6" r="1.9"/><path d="M7.2 12h9.9M9.6 12l7.7-5.7M9.6 12l7.7 5.7"/>',
    'database': '<ellipse cx="12" cy="6" rx="7.2" ry="3"/><path d="M4.8 6v12c0 1.7 3.2 3 7.2 3s7.2-1.3 7.2-3V6M4.8 12c0 1.7 3.2 3 7.2 3s7.2-1.3 7.2-3"/>',
    'files': '<path d="M3.4 7.6a2 2 0 0 1 2-2h4.1l2.1 2.6h7a2 2 0 0 1 2 2v7.2a2 2 0 0 1-2 2H5.4a2 2 0 0 1-2-2z"/>',
    'outside': '<path d="M7.4 18.8a4.4 4.4 0 0 1-.7-8.75 5.9 5.9 0 0 1 11.4 1.35 3.75 3.75 0 0 1-.6 7.4z"/>',
    'model': '<path d="M11 3.6l1.9 5 5 1.9-5 1.9-1.9 5-1.9-5-5-1.9 5-1.9zM18.4 14.6v4.8M16 17h4.8"/>',
}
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


def need_icon(item, where):
    if item.get('icon') not in ICONS:
        raise ValueError(f'{where} needs icon, the kind of thing it is: {", ".join(ICONS)}. Choose by what it does, whatever product it is built on')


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
        found[item['id']] = {'name': item['name'], 'what': item['what'], 'tone': 'internal', 'state': state_of(item), 'change': item.get('change', ''), 'icon': item.get('icon')}
    for item in entries(data, 'data'):
        found[item['id']] = {'name': item['store'], 'what': item['what'], 'tone': 'store', 'state': state_of(item), 'change': item.get('change', ''), 'icon': item.get('icon'),
                             'entities': {entity['name']: state_of(entity) for entity in item.get('entities', [])}}
    for item in entries(data, 'uses'):
        found[item['id']] = {'name': item['name'], 'what': item['what'], 'tone': 'external' if item.get('outside', False) else 'internal',
                             'state': 'changed' if item.get('change') else 'old', 'change': item.get('change', ''), 'paid': item.get('paid', False), 'icon': item.get('icon')}
    return found


def state_of(item):
    """An entry this design declares is new unless it says what changes about something already there."""
    return 'changed' if item.get('change') else 'new'


def words(text):
    return len(text.split())


def check_touches(owner, known, stores, at, limit=TOUCH_LIMIT):
    """What a step or a stop on the picture reads, writes or calls: a known part, and on a store the thing touched."""
    if len(owner.get('touches', [])) > limit:
        raise ValueError(f'{at} touches {len(owner["touches"])} things; show the {limit} that matter most')
    for touch in owner.get('touches', []):
        if touch.get('verb') not in VERBS:
            raise ValueError(f'A touch in {at} needs verb: {", ".join(VERBS)}')
        if touch.get('part') not in known:
            raise ValueError(f'A touch in {at} names an unknown part: {touch.get("part")}. Name a part from runs, data or uses by its id')
        # "Writes Postgres" leaves the reader asking what; a touch on a store names what is read or written.
        if 'item' in touch or touch['part'] in stores:
            need(touch, ('item',), f'A touch in {at} on {touch["part"]}, naming what it {touch["verb"]} there,')


def validate_picture(data, known, stores):
    """The picture is a few chains of boxes: what starts the work, then each part it passes through, in order."""
    paths = entries(data, 'picture')
    if len(paths) > PATH_LIMIT:
        raise ValueError(f'The picture has {len(paths)} paths; draw at most {PATH_LIMIT}. It shows the main path of the new work, and the rest is in the sections below it')
    total = 0
    for number, path in enumerate(paths, 1):
        where = f'Picture path {number}'
        if len(paths) > 1:
            need(path, ('title',), f'{where}, in a picture with more than one path,')
        start = path.get('start') if isinstance(path.get('start'), dict) else {}
        need(start, ('name', 'what'), f'{where} start')
        need_icon(start, f'{where} start')
        stops = path.get('stops')
        if not isinstance(stops, list) or not stops or not all(isinstance(stop, dict) for stop in stops):
            raise ValueError(f'{where} needs stops: each part the work passes through, in order')
        for position, stop in enumerate(stops, 1):
            at = f'{where} stop {position}'
            need(stop, ('part', 'via', 'does'), at)
            if stop['part'] not in known:
                raise ValueError(f'{at} names an unknown part: {stop["part"]}. Name a part from runs, data or uses by its id')
            if words(stop['does']) > DOES_LIMIT:
                raise ValueError(f'{at} takes {words(stop["does"])} words to say what the part does; keep it to {DOES_LIMIT}. The steps under How it works carry the detail')
            if words(stop['via']) > VIA_LIMIT:
                raise ValueError(f'{at}: the label on the arrow into it runs to {words(stop["via"])} words; keep it to {VIA_LIMIT}: the call, message or event that hands the work on')
            records(stop, ('touches',), at)
            check_touches(stop, known, stores, at, STOP_TOUCH_LIMIT)
        total += len(stops)
    if total > STOP_LIMIT:
        raise ValueError(f'The picture has {total} boxes; draw at most {STOP_LIMIT}. More than that is not taken in at a glance: keep the path the new work takes and leave the rest to the sections below')


def validate_flow(flow, data, flow_ids, known, stores):
    where = f'Flow "{flow["id"]}"'
    if not re.fullmatch(SLUG, flow['id']):
        raise ValueError('Flow IDs must be lowercase slugs')
    trigger = flow.get('trigger') if isinstance(flow.get('trigger'), dict) else {}
    # A trigger is drawn as a box: its short name, the mechanism it is, and the part it starts.
    need(trigger, ('when', 'short', 'what', 'starts'), f'{where} trigger')
    if 'icon' in trigger:
        need_icon(trigger, f'{where} trigger')
    if trigger['starts'] not in known:
        raise ValueError(f'{where} trigger starts an unknown part: {trigger["starts"]}')
    steps = flow.get('steps')
    if not isinstance(steps, list) or not steps:
        raise ValueError(f'{where} needs steps')
    if len(steps) > FLOW_STEP_LIMIT:
        raise ValueError(f'{where} has {len(steps)} steps; a flow a reader can hold has at most {FLOW_STEP_LIMIT}. Keep the steps that carry the new mechanism and leave the rest to the design')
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
        check_touches(step, known, stores, at)
        if len(step.get('branches', [])) > BRANCH_LIMIT:
            raise ValueError(f'{at} has {len(step["branches"])} branches; show at most {BRANCH_LIMIT}, the ones that change what happens next. Routine error handling stays in the design')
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
            if key == 'picture':
                # A path is checked with the parts it names, once those are known; it cites no design section of its own.
                continue
            need(item, REQUIRED[key], where)
            if key in ('runs', 'data'):
                need_icon(item, f'{where} ({item["id"]})')
            if key == 'runs' and 'change' in item:
                raise ValueError(f'{item["name"]} under runs is marked as a change, but runs lists only what this design adds to run. A part already there that it changes goes under uses, with change')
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
        need_icon(item, f'uses "{item["id"]}"')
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
    stores = {item['id'] for item in entries(data, 'data')}
    validate_picture(data, set(part_ids), stores)
    for flow in entries(data, 'flows'):
        validate_flow(flow, data, flow_ids, set(part_ids), stores)
    total = sum(len(flow['steps']) for flow in entries(data, 'flows'))
    if total > STEP_LIMIT:
        raise ValueError(f'The flows have {total} steps between them; the page carries at most {STEP_LIMIT}. Walk through the new mechanism only: '
                         'existing behaviour this design alters in one respect is one line under "also", and the rest stays in the design')
    named = {step['by'] for flow in entries(data, 'flows') for step in flow['steps']}
    named |= {touch['part'] for flow in entries(data, 'flows') for step in flow['steps'] for touch in step.get('touches', [])}
    named |= {flow['trigger']['starts'] for flow in entries(data, 'flows')}
    named |= {stop['part'] for path in entries(data, 'picture') for stop in path['stops']}
    named |= {touch['part'] for path in entries(data, 'picture') for stop in path['stops'] for touch in stop.get('touches', [])}
    unused = [item['id'] for item in entries(data, 'uses') if item['id'] not in named]
    if unused:
        raise ValueError(f'uses lists parts neither the picture nor a flow touches: {unused}')
    also = data.get('also', [])
    if not isinstance(also, list) or not all(isinstance(item, dict) for item in also):
        raise ValueError('also is a list of objects')
    if len(also) > ALSO_LIMIT:
        raise ValueError(f'also has {len(also)} entries; keep the {ALSO_LIMIT} a reader would want to know before the build')
    for item in also:
        need(item, ('what', 'change'), 'An entry in "also"')
        if words(item['change']) > ALSO_WORDS:
            raise ValueError(f'The change to "{item["what"]}" under also runs to {words(item["change"])} words; it is one line, at most {ALSO_WORDS}')
        records(item, ('refs',), 'An entry in "also"')
        check_refs(item.get('refs', []), sources, 'An entry in "also"')
    for store in entries(data, 'data'):
        # What it holds and why it was chosen are asked of a store this design adds; one already there says what changes.
        if not store.get('change'):
            need(store, ('holds', 'why'), f'{store["store"]}, a store this design adds,')
        elif store.get('holds') or store.get('why'):
            raise ValueError(f'{store["store"]} is already there, so it says only what changes: take off holds and why')
        if len(store.get('why', '').split()) > WHY_LIMIT:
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
    count = words(visible_text(data))
    if count > WORD_LIMIT:
        raise ValueError(f'The page runs to {count} visible words, {count - WORD_LIMIT} over the {WORD_LIMIT} it carries. Take off the entries a reader would miss least, from among the smaller changes, the fields that are not keys and the choices cheapest to undo, '
                         'and let changed interfaces of one kind share a row. Labels and table cells may be tightened; a step or a choice is never cut down to a fragment')


def manifest(data, root):
    return {
        'sources': {s['path']: digest((root / s['path']).read_bytes()) for s in data['sources'].values()},
        'editorial': authoring_digest(data),
        'template': digest(TEMPLATE.read_bytes()),
        'renderer': digest(Path(__file__).read_bytes()),
    }


def visible_text(data):
    """Everything a reader sees with the expanders closed: the steps of a flow, interface shapes, the reasons for a choice and the review's list of fixes open on a click."""
    review, stack, registry = data['review'], data['stack'], parts(data)
    text = [data['title'], data['summary'], data.get('context', ''), stack['standard'], review['verdict'], review.get('not_verified', '')]
    text += [value for departure in stack.get('departures', []) for value in (departure['what'], departure['because'])]
    text += [line for key in ('questions', 'open_questions') for line in review.get(key, [])]
    text += [data[key]['none'] for key in SECTIONS if isinstance(data[key], dict)]
    text += [f'{item["name"]} {item["what"]} {item.get("change", "")}' for item in entries(data, 'uses')]
    text += [f'{item["what"]} {item["change"]}' for item in data.get('also', [])]
    for path in entries(data, 'picture'):
        text += [path.get('title', ''), path['start']['name'], path['start']['what']]
        for stop in path['stops']:
            text += [stop['via'], stop['does']] + [touch_words(touch, registry) for touch in stop.get('touches', [])]
    for flow in entries(data, 'flows'):
        text += [flow['title'], flow['result'], flow['trigger']['when']]
    for store in entries(data, 'data'):
        text += [store['store'], store['what'], store.get('holds', ''), store.get('why', ''), store.get('cost', ''), store.get('change', '')]
        for entity in store.get('entities', []):
            text += [entity['name'], entity['purpose'], entity.get('change', '')]
            text += [f'{field["name"]} {field["meaning"]}' for field in entity.get('fields', [])]
    for item in entries(data, 'interfaces'):
        text += [item['name'], item['kind'], item['purpose'], item.get('change', '')]
    for item in entries(data, 'runs'):
        text += [item[field] for field in ('name', 'what', 'when', 'cost', 'watch')] + [item.get('change', '')]
    text += [item['choice'] for item in entries(data, 'decisions')]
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


def tag(state):
    """The word that says whether a thing is new or changed. What is already there is drawn dashed and carries no word."""
    return f'<span class="st {state}">{STATES[state]}</span>' if state != 'old' else ''


def change_markup(item):
    """An entry is new unless it says what changes about something already there."""
    if not item.get('change'):
        return tag('new'), ''
    return tag('changed'), f'<p class="change-note"><strong>What changes:</strong> {esc(item["change"])}</p>'


def touch_label(touch, registry):
    """What a touch names and what that is: an item is placed in its store, a part is followed by its kind."""
    part = registry[touch['part']]
    return (touch['item'], part['name']) if touch.get('item') else (part['name'], part['what'])


def touch_words(touch, registry):
    return ' '.join((touch['verb'], *touch_label(touch, registry)))


def touched_entity(touch, registry):
    """The entity a touched item belongs to, when Where data lives describes it."""
    item = touch.get('item', '')
    for entity in registry[touch['part']].get('entities', {}):
        if item == entity or item.startswith(entity + '.'):
            return entity
    return ''


def touch_markup(touch, registry):
    """A label for one thing read, written or called: its name, what kind of thing it is, and whether this design adds or changes it."""
    part = registry[touch['part']]
    named, kind = touch_label(touch, registry)
    entity = touched_entity(touch, registry)
    if entity:
        state, anchor = part['entities'][entity], f'item-{touch["part"]}-{slug(entity)}'
    else:
        # Something inside a store that Where data lives does not list is already there and only used.
        state, anchor = ('old' if touch.get('item') else part['state']), 'part-' + touch['part']
    paid = '<span class="paid">paid</span>' if part.get('paid') else ''
    return (f'<a class="chip {part["tone"]} {state}" href="#{esc(anchor)}">{esc(touch["verb"])} <b>{esc(named)}</b>'
            f'<span class="chip-kind">{esc(kind)}</span>{paid}{tag(state)}</a>')


def node(name, what, style, href='', ident='', mark='', icon=''):
    """A box: a picture of the kind of thing it is, what it is called and what it is."""
    element, link = ('a', f' href="#{esc(href)}"') if href else ('div', '')
    anchor = f' id="{esc(ident)}"' if ident else ''
    drawn = f'<svg class="ico" viewBox="0 0 24 24" aria-hidden="true">{ICONS[icon]}</svg>' if icon else ''
    return f'<{element} class="node {style}{" pictured" if icon else ""}"{anchor}{link}>{drawn}{mark}<b>{esc(name)}</b><span>{esc(what)}</span></{element}>'


def runner(ident, registry):
    part = registry[ident]
    return node(part['name'], part['what'], 'runner ' + part['state'], 'part-' + ident, mark=tag(part['state']), icon=part['icon'])


ARROW = '<span class="map-arrow" aria-hidden="true"></span>'
KEY = ('<p class="map-key"><span class="key-box new"></span>new <span class="key-box changed"></span>changed by this design '
       '<span class="key-box old"></span>already there, and unchanged</p>')


def flow_markup(flow, titles, sources, registry):
    """One flow, drawn in the order it happens: what starts it, what runs, then each step beside what it reads, writes or calls."""
    trigger, steps, doing = flow['trigger'], [], flow['trigger']['starts']
    how = f'<p class="how">{esc(trigger["how"])}</p>' if trigger.get('how') else ''
    for step in flow['steps']:
        # A step done by a different part than the one before it is a handover, and the reader is shown it.
        if step['by'] != doing:
            doing = step['by']
            steps.append(f'<li class="handoff"><span class="label">Then, in</span>{runner(doing, registry)}</li>')
        existing = step.get('existing', False)
        placed = '<span class="tag">already there</span>' if existing else ''
        touches = ''.join(touch_markup(touch, registry) for touch in step.get('touches', []))
        touches = f'<div class="step-touches">{touches}</div>' if touches else ''
        branches = ''.join(f'<li><strong>{esc(branch["when"])}:</strong> {esc(branch["then"])}</li>' for branch in step.get('branches', []))
        branches = f'<ul class="branches">{branches}</ul>' if branches else ''
        starts = f'<p class="next-flow">Starts <a href="#flow-{esc(step["starts"])}">{esc(titles[step["starts"]])}</a></p>' if step.get('starts') else ''
        steps.append(f'<li class="step{" existing" if existing else ""}"><div class="step-main"><div class="step-text">{esc(step["text"])}{placed}</div>{branches}{starts}</div>{touches}</li>')
    count = len(flow['steps'])
    return (f'<article class="card flow" id="flow-{esc(flow["id"])}"><h3>{esc(flow["title"])}</h3>'
            f'<p class="trigger"><span class="label">Starts when</span> {esc(trigger["when"])}</p>'
            f'<p class="result"><strong>Ends with:</strong> {esc(flow["result"])}</p>'
            f'<details class="walk"><summary>Step by step: {count} step{"s" if count != 1 else ""}</summary>'
            f'<div class="flow-head">{node(trigger["short"], trigger["what"], "starter", icon=trigger.get("icon", ""))}{ARROW}{runner(trigger["starts"], registry)}</div>{how}'
            f'<ol class="steps">{"".join(steps)}</ol></details>{refs_markup(flow["refs"], sources)}</article>')


def picture_markup(data, registry):
    """The picture that opens the page: the path the new work takes, one box for each part it passes through.

    Each box says whether the part is new, changed or already there, the arrow into it names what hands the work on,
    and beside it is one line on what the part does here with the few things it keeps or calls. A part that is not a
    store is described at its first box; later labels and boxes for it link there.
    """
    paths = entries(data, 'picture')
    if not paths:
        return f'<p class="none">{esc(data["picture"]["none"])}</p>'
    described = {item['id'] for key in ('runs', 'data') for item in entries(data, key)}
    drawn, noted = [], set()
    for path in paths:
        start = path['start']
        stops = []
        for stop in path['stops']:
            part, ident = registry[stop['part']], stop['part']
            # A part with no entry of its own below is described here, so labels elsewhere can link to it.
            anchor = f'part-{ident}' if ident not in described else ''
            if anchor:
                described.add(ident)
            box = node(part['name'], part['what'], 'pbox ' + part['state'], '' if anchor else 'part-' + ident, anchor, tag(part['state']), part['icon'])
            # A part on more than one path says what changes about it once.
            change = f'<p class="change-note"><strong>What changes:</strong> {esc(part["change"])}</p>' if part['change'] and ident not in noted else ''
            noted.add(ident)
            touches = ''.join(touch_markup(touch, registry) for touch in stop.get('touches', []))
            touches = f'<div class="stop-touches">{touches}</div>' if touches else ''
            stops.append(f'<li class="stop"><p class="via"><span>{esc(stop["via"])}</span></p>'
                         f'<div class="stop-row">{box}<div class="stop-says"><p>{esc(stop["does"])}</p>{change}{touches}</div></div></li>')
        title = f'<h3>{esc(path["title"])}</h3>' if path.get('title') else ''
        drawn.append(f'<div class="path">{title}{node(start["name"], start["what"], "starter", icon=start["icon"])}<ol class="stops">{"".join(stops)}</ol></div>')
    listed = ''.join(f'<li id="part-{esc(item["id"])}"><b>{esc(item["name"])}</b> {esc(item["what"])}'
                     + ('<span class="paid">paid</span>' if item.get('paid') else '')
                     + (f' {tag("changed")} {esc(item["change"])}' if item.get('change') else '') + '</li>'
                     for item in entries(data, 'uses') if item['id'] not in described)
    also = f'<div class="uses"><p class="label">Outside services and existing parts it uses</p><ul>{listed}</ul></div>' if listed else ''
    return f'<article class="card picture">{KEY}{"".join(drawn)}{also}</article>'


def uses_markup(data):
    """With no picture, the outside services and existing parts the flows use are still listed, so their labels have somewhere to point."""
    listed = ''.join(f'<li id="part-{esc(item["id"])}"><b>{esc(item["name"])}</b> {esc(item["what"])}'
                     + ('<span class="paid">paid</span>' if item.get('paid') else '')
                     + (f' {tag("changed")} {esc(item["change"])}' if item.get('change') else '') + '</li>' for item in entries(data, 'uses'))
    return f'<article class="card"><div class="uses plain-uses"><p class="label">Outside services and existing parts it uses</p><ul>{listed}</ul></div></article>' if listed else ''


def also_markup(data, sources):
    """Existing behaviour this design alters in one respect: one line each, never a flow of its own."""
    items = data.get('also', [])
    if not items:
        return ''
    rows = ''.join(f'<li><b>{esc(item["what"])}</b> {esc(item["change"])}{refs_markup(item.get("refs", []), sources)}</li>' for item in items)
    return f'<article class="card also"><h3>Smaller changes to what is already there</h3><ul>{rows}</ul></article>'


def data_markup(stores, sources):
    """The stores in a line each, then every record in one table, new before changed, as the interfaces are."""
    lines, rows = [], []
    # A table whose records name no fields gets no empty column.
    with_fields = any(entity.get('fields') for store in stores for entity in store.get('entities', []))
    for store in stores:
        badge, note = change_markup(store)
        facts = ''.join(f'<span class="fact"><span class="label">{label}</span> {esc(store[key])}</span>'
                        for key, label in (('holds', 'Holds'), ('why', 'Why here'), ('cost', 'Costs')) if store.get(key))
        facts = f'<p class="store-facts">{facts}</p>' if facts else ''
        lines.append(f'<li id="part-{esc(store["id"])}"><b>{esc(store["store"])}</b><span class="badge">{esc(store["what"])}</span>{badge}'
                     f'{facts}{note}{refs_markup(store["refs"], sources)}</li>')
        for entity in store.get('entities', []):
            entity_badge, entity_note = change_markup(entity)
            fields = ''.join(f'<li><code>{esc(field["name"])}</code> {esc(field["meaning"])}</li>' for field in entity.get('fields', []))
            keyed = f'<td><ul>{fields}</ul></td>' if with_fields else ''
            rows.append((bool(entity.get('change')), f'<tr id="item-{esc(store["id"])}-{esc(slug(entity["name"]))}"><td><code>{esc(entity["name"])}</code>{entity_badge}</td>'
                         f'<td><a href="#part-{esc(store["id"])}">{esc(store["store"])}</a></td><td>{esc(entity["purpose"])}{entity_note}</td>{keyed}</tr>'))
    heading = '<th>Key fields</th>' if with_fields else ''
    table = ('<article class="card records"><table class="entities"><thead><tr><th>Record</th><th>Stored in</th><th>What it is</th>' + heading + '</tr></thead><tbody>'
             + ''.join(row for _, row in sorted(rows, key=lambda row: row[0])) + '</tbody></table></article>') if rows else ''
    return f'<article class="card"><ul class="stores">{"".join(lines)}</ul></article>{table}'


def interface_row(item, sources):
    badge, note = change_markup(item)
    refs = refs_markup(item['refs'], sources)
    more = f'<details><summary>Shape</summary><pre>{esc(item["shape"])}</pre>{refs}</details>' if item.get('shape') else refs
    return (f'<tr><td><code>{esc(item["name"])}</code>{badge}</td><td>{esc(item["kind"])}</td>'
            f'<td>{esc(item["purpose"])}{note}{more}</td></tr>')


def interfaces_markup(items, sources):
    """One table, new before changed, so the names this work introduces are read first."""
    ordered = sorted(items, key=lambda item: bool(item.get('change')))
    return ('<article class="card interfaces"><table class="entities"><thead><tr><th>Name</th><th>Kind</th><th>What it is for</th></tr></thead><tbody>'
            + ''.join(interface_row(item, sources) for item in ordered) + '</tbody></table></article>')


def run_markup(item, sources):
    badge, note = change_markup(item)
    return (f'<article class="card run" id="part-{esc(item["id"])}"><h3><code>{esc(item["name"])}</code><span class="badge">{esc(item["what"])}</span>{badge}</h3>'
            f'<dl class="facts"><dt>Runs</dt><dd>{esc(item["when"])}</dd><dt>Costs</dt><dd>{esc(item["cost"])}</dd><dt>If it fails</dt><dd>{esc(item["watch"])}</dd></dl>{note}{refs_markup(item["refs"], sources)}</article>')


def decision_markup(item, sources):
    """The choice is read at a glance; why it was made and what undoing it takes open on a click."""
    return (f'<article class="card decision"><h3>{esc(item["choice"])}</h3><details><summary>Why, and what changing it later takes</summary>'
            f'<dl class="facts"><dt>Because</dt><dd>{esc(item["because"])}</dd><dt>To change later</dt><dd>{esc(item["cost_to_change"])}</dd></dl>{refs_markup(item["refs"], sources)}</details></article>')


def plain_list(items):
    return '<ul class="plain">' + ''.join(f'<li>{esc(text)}</li>' for text in items) + '</ul>'


def tally(data):
    """Under the title, how much this design adds and how much it changes, counted from the entries below."""
    def count(items, changed):
        return sum(1 for item in items if bool(item.get('change')) == changed)

    def said(number, one, many):
        return f'{number} {one if number == 1 else many}' if number else ''

    records_ = [entity for store in entries(data, 'data') for entity in store.get('entities', [])]
    new = [said(count(entries(data, 'runs'), False), 'thing to run', 'things to run'), said(count(entries(data, 'data'), False), 'store', 'stores'),
           said(count(records_, False), 'record', 'records'), said(count(entries(data, 'interfaces'), False), 'interface', 'interfaces')]
    # A changed store is counted by its records; one that lists none is counted itself.
    bare = [store for store in entries(data, 'data') if not store.get('entities')]
    changed = [said(count(entries(data, 'uses'), True), 'existing part', 'existing parts'), said(count(bare, True), 'store', 'stores'),
               said(count(records_, True), 'record', 'records'), said(count(entries(data, 'interfaces'), True), 'interface', 'interfaces')]
    lines = [f'<span class="tally-line"><b class="st {state}">{label}</b> {esc(", ".join(filter(None, counts)))}</span>'
             for state, label, counts in (('new', 'Adds', new), ('changed', 'Changes', changed)) if any(counts)]
    return f'<p class="tally">{"".join(lines)}</p>' if lines else ''


def render(data, root):
    validate(data, root)
    proof = manifest(data, root)
    version = digest(json.dumps(proof, sort_keys=True).encode())[:12]
    sources = data['sources']
    registry = parts(data)
    titles = {flow['id']: flow['title'] for flow in entries(data, 'flows')}
    builders = {
        'flows': lambda item: flow_markup(item, titles, sources, registry),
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
        if key == 'picture':
            # With no picture, what the flows use is still listed, so every label has somewhere to point.
            body = picture_markup(data, registry) + ('' if items else uses_markup(data))
        elif not items:
            body = f'<p class="none">{esc(data[key]["none"])}</p>'
        elif key == 'interfaces':
            body = interfaces_markup(items, sources)
        elif key == 'data':
            body = data_markup(items, sources)
        else:
            body = ''.join(builders[key](item) for item in items)
        block(ident, title, intro, body + (also_markup(data, sources) if key == 'flows' else ''))
    stack = data['stack']
    departures = stack.get('departures', [])
    departed = ('<h3 id="stack-departures">Departures</h3>' + plain_list(f'{d["what"]}: {d["because"]}' for d in departures)) if departures else '<h3>Departures</h3><p>None.</p>'
    block('stack', 'Technology', 'What it is built on, and where it leaves the standard it follows.',
          f'<article class="card stack"><p>{esc(stack["standard"])}</p>{departed}</article>')
    review = data['review']
    pieces = [f'<p class="verdict">{esc(review["verdict"])}</p>']
    for key, heading in (('questions', 'Questions for you'), ('open_questions', 'Still open in the design')):
        if review.get(key):
            pieces.append(f'<h3 id="review-{key}">{heading}</h3>{plain_list(review[key])}')
    if review.get('not_verified'):
        pieces.append(f'<h3>Not verified</h3><p>{esc(review["not_verified"])}</p>')
    if review.get('changes'):
        fixes = len(review['changes'])
        pieces.append(f'<details id="review-changes"><summary>What the review changed: {fixes} fix{"es" if fixes != 1 else ""}</summary>{plain_list(review["changes"])}</details>')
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
    replacements = {'TITLE': esc(data['title']), 'SUMMARY': esc(data['summary']), 'SCOPE': scope, 'TALLY': tally(data), 'ASKS': asks, 'DATE': esc(data['date']), 'VERSION': version,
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
    count = words(visible_text(data))
    steps = step_words(data)
    folded = sum(steps)
    absent = [SECTIONS[key][1] for key in SECTIONS if isinstance(data[key], dict)]
    boxes = sum(len(path['stops']) for path in entries(data, 'picture'))
    print(f'Built {args.output.name}: {len(output.encode())} bytes; {count} visible words of at most {WORD_LIMIT}, about {max(1, round(count / READING_SPEED))} min to read, and {folded} more in the steps behind their expanders; '
          f'{boxes} box{"" if boxes == 1 else "es"} in the picture; {len(entries(data, "flows"))} flows, {len(steps)} steps, longest step {max(steps, default=0)} words; '
          f'{len(entries(data, "decisions"))} decisions; {len(data["review"].get("questions", []))} questions for the reader; '
          f'sections with nothing new: {", ".join(absent) or "none"}.')


if __name__ == '__main__':
    main()
