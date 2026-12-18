"""Behavioral checks with a fictional project, independent of any private design."""
import copy
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from render_overview import ICONS, SECTIONS, authoring_digest, embedded_json, load_authoring, render, validate, visible_text

SCRIPT = Path(__file__).with_name('render_overview.py')


def ico(kind):
    return f'<svg class="ico" viewBox="0 0 24 24" aria-hidden="true">{ICONS[kind]}</svg>'


class OverviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / 'technical-design.md').write_text('# Technical Design: Class reminders\n## Reminder Job\nA nightly job.\n')
        refs = [{'source': 'design', 'anchor': 'reminder-job', 'label': 'Reminder Job'}]
        self.data = {
            'title': 'Class reminders', 'kind': 'new-part', 'date': '2026-01-15',
            'summary': 'A nightly job texts each resident the day before their class.',
            'context': 'Added to the class bookings application.',
            'sources': {'design': {'path': 'technical-design.md', 'url': 'https://example.org/class-reminders/technical-design.md', 'label': 'Full technical design'}},
            'picture': [{
                'start': {'name': 'Daily at 6:00 PM', 'what': 'Schedule', 'icon': 'schedule'},
                'stops': [{'part': 'reminder-job', 'via': 'starts a container task', 'does': 'Texts each resident who has a class tomorrow, once.',
                           'touches': [{'verb': 'reads', 'part': 'app-db', 'item': 'bookings'}, {'verb': 'writes', 'part': 'app-db', 'item': 'reminder'}]},
                          {'part': 'sms', 'via': 'one API call for each text', 'does': 'Delivers the text.'}],
            }],
            'flows': [
                {'id': 'nightly-reminders', 'title': 'Nightly reminder run', 'refs': refs,
                 'trigger': {'when': 'Every day at 6:00 PM', 'how': 'A schedule starts the reminder job as a container task.',
                             'short': 'Daily at 6:00 PM', 'what': 'Schedule', 'starts': 'reminder-job'},
                 'steps': [
                     {'text': 'Find every booking for a class that starts tomorrow and has had no reminder yet.', 'by': 'reminder-job',
                      'touches': [{'verb': 'reads', 'part': 'app-db', 'item': 'bookings'}]},
                     {'text': 'Send each of those residents one text with the class name, time and room.', 'by': 'reminder-job',
                      'touches': [{'verb': 'calls', 'part': 'sms'}],
                      'branches': [{'when': 'The provider refuses a number', 'then': 'the reminder is recorded as failed and not tried again.'}]},
                     {'text': 'Record one reminder per booking, sent or failed, so tomorrow night skips it.', 'by': 'reminder-job',
                      'touches': [{'verb': 'writes', 'part': 'app-db', 'item': 'reminder'}], 'starts': 'failed-report'},
                 ],
                 'result': 'Every booking for tomorrow has exactly one reminder row.'},
                {'id': 'failed-report', 'title': 'Failed reminder report', 'refs': refs,
                 'trigger': {'when': 'The nightly run ends', 'how': 'The reminder job calls it as its last step.',
                             'short': 'Nightly run ends', 'what': 'Last step of the reminder job', 'starts': 'reminder-job'},
                 'steps': [{'text': 'Email the front desk the residents whose reminder failed.', 'by': 'reminder-job'}],
                 'result': 'The front desk has the list before opening.'},
            ],
            'uses': [{'id': 'sms', 'name': 'SMS provider', 'what': 'Text message API', 'icon': 'outside', 'outside': True, 'paid': True}],
            'data': [{'id': 'app-db', 'store': 'Postgres', 'what': 'The application database', 'icon': 'database', 'holds': 'One row for each reminder sent or failed.', 'why': 'House standard.', 'refs': refs,
                      'entities': [{'name': 'reminder', 'purpose': 'One attempt to remind one booking.',
                                    'fields': [{'name': 'booking_id', 'meaning': 'the booking reminded; unique, so a booking gets one reminder'}]}]}],
            'interfaces': [{'name': 'POST /api/reminders/{id}/resend', 'kind': 'API endpoint', 'purpose': 'The front desk sends a failed reminder again.',
                            'shape': 'Response: {"status": "sent"}', 'refs': refs}],
            'runs': [{'id': 'reminder-job', 'name': 'reminder-job', 'what': 'Container task', 'icon': 'job', 'when': 'Nightly, about two minutes.', 'cost': 'Under $1 a month, plus each text.',
                      'watch': 'A failed run raises the existing on-call alarm.', 'refs': refs}],
            'decisions': [{'choice': 'Reminders are sent by one nightly job, run the evening before each class.', 'because': 'A booking can be cancelled or moved until the day before.',
                           'cost_to_change': 'Sending at another moment means rebuilding the job and the one-reminder-per-booking rule.', 'refs': refs}],
            'stack': {'standard': 'Container tasks, Postgres and a schedule, as the house standard sets.', 'departures': []},
            'review': {'verdict': 'Sound as drafted; two fixes made.', 'questions': ['Should a failed reminder be tried again the same night?']},
        }

    def refused(self, message, data=None):
        with self.assertRaisesRegex(ValueError, message):
            validate(data or self.data, self.root)

    def test_page_shows_every_section_in_order(self):
        output = render(self.data, self.root)
        positions = [output.index(f'<section class="block" id="{ident}"') for ident, _, _ in SECTIONS.values()]
        positions += [output.index('id="stack"'), output.index('id="review"')]
        self.assertEqual(positions, sorted(positions))
        self.assertIn('New part of an existing application', output)
        self.assertIn('Added to the class bookings application.', output)

    def test_flow_shows_trigger_steps_touches_branches_and_result(self):
        output = render(self.data, self.root)
        self.assertIn('Every day at 6:00 PM', output)
        self.assertEqual(output.count('<li class="step">'), 4)
        self.assertIn('<a class="chip external old" href="#part-sms">calls <b>SMS provider</b><span class="chip-kind">Text message API</span><span class="paid">paid</span></a>', output)
        # A table the design only reads is already there; the one it adds is marked new and links to its entry.
        self.assertIn('<a class="chip store old" href="#part-app-db">reads <b>bookings</b><span class="chip-kind">Postgres</span></a>', output)
        self.assertIn('<a class="chip store new" href="#item-app-db-reminder">writes <b>reminder</b><span class="chip-kind">Postgres</span><span class="st new">New</span></a>', output)
        self.assertIn('<tr id="item-app-db-reminder">', output)
        # The flow opens with what starts it and what runs, then its steps in order, each beside what it touches.
        flow = output[output.index('id="flow-nightly-reminders"'):output.index('id="flow-failed-report"')]
        # A flow shows what starts it and what is true at its end; its steps open on a click.
        self.assertLess(flow.index('<strong>Ends with:</strong>'), flow.index('<details class="walk"><summary>Step by step: 3 steps</summary>'))
        self.assertLess(flow.index('<details class="walk">'), flow.index('<ol class="steps">'))
        self.assertIn('<div class="flow-head"><div class="node starter"><b>Daily at 6:00 PM</b><span>Schedule</span></div>', flow)
        self.assertIn('<a class="node runner new pictured" href="#part-reminder-job">' + ico('job') + '<span class="st new">New</span><b>reminder-job</b><span>Container task</span></a></div>', flow)
        self.assertLess(flow.index('reads <b>bookings</b>'), flow.index('calls <b>SMS provider</b>'))
        self.assertLess(flow.index('calls <b>SMS provider</b>'), flow.index('writes <b>reminder</b>'))
        self.assertNotIn('class="handoff"', flow)
        self.assertIn('<strong>The provider refuses a number:</strong>', output)
        self.assertIn('Starts <a href="#flow-failed-report">Failed reminder report</a>', output)
        self.assertIn('<strong>Ends with:</strong> Every booking for tomorrow has exactly one reminder row.', output)

    def picture_of(self, output):
        start = output.index('<article class="card picture">')
        return output[start:output.index('</article>', start)]

    def test_picture_comes_first_and_draws_the_path_in_order(self):
        output = render(self.data, self.root)
        chart = self.picture_of(output)
        self.assertLess(output.index('<article class="card picture">'), output.index('id="how-it-works"'))
        # What starts the work, then each part it passes through, the arrow into each naming what hands the work on.
        self.assertIn('<div class="path"><div class="node starter pictured">' + ico('schedule') + '<b>Daily at 6:00 PM</b><span>Schedule</span></div><ol class="stops">', chart)
        job = ('<li class="stop"><p class="via"><span>starts a container task</span></p><div class="stop-row">'
               '<a class="node pbox new pictured" href="#part-reminder-job">' + ico('job') + '<span class="st new">New</span><b>reminder-job</b><span>Container task</span></a>'
               '<div class="stop-says"><p>Texts each resident who has a class tomorrow, once.</p>')
        self.assertIn(job, chart)
        # A part with no entry of its own below is described at its box, and labels elsewhere link there.
        provider = '<div class="node pbox old pictured" id="part-sms">' + ico('outside') + '<b>SMS provider</b><span>Text message API</span></div>'
        self.assertLess(chart.index(job), chart.index(provider))
        self.assertNotIn('class="uses"', output)
        for anchor in re.findall(r'href="#([^"]+)"', output):
            self.assertIn(f'id="{anchor}"', output)

    def store_already_there(self):
        store = self.data['data'][0]
        del store['holds'], store['why']
        store['change'] = 'Gains one table.'

    def test_picture_tells_new_from_changed_from_already_there(self):
        self.store_already_there()
        self.data['picture'][0]['stops'].insert(1, {'part': 'app-db', 'via': 'one row for each text', 'does': 'Keeps what was sent.',
                                                    'touches': [{'verb': 'writes', 'part': 'app-db', 'item': 'reminder'}]})
        chart = self.picture_of(render(self.data, self.root))
        self.assertIn('class="node pbox new pictured" href="#part-reminder-job">' + ico('job') + '<span class="st new">New</span>', chart)
        self.assertIn('class="node pbox changed pictured" href="#part-app-db">' + ico('database') + '<span class="st changed">Changed</span>', chart)
        self.assertIn('<p class="change-note"><strong>What changes:</strong> Gains one table.</p>', chart)
        self.assertIn('class="node pbox old pictured" id="part-sms">' + ico('outside') + '<b>SMS provider</b>', chart)
        self.assertIn('<span class="key-box new"></span>new <span class="key-box changed"></span>changed by this design <span class="key-box old"></span>already there', chart)

    def test_part_off_the_picture_is_listed_under_it(self):
        self.data['picture'][0]['stops'].pop()
        output = render(self.data, self.root)
        self.assertIn('<li id="part-sms"><b>SMS provider</b> Text message API<span class="paid">paid</span></li>', self.picture_of(output))

    def test_every_part_says_what_kind_of_thing_it_is(self):
        cases = [
            (lambda d: d['runs'][0].pop('icon'), r'\(reminder-job\) needs icon'),
            (lambda d: d['data'][0].update(icon='dynamodb'), r'\(app-db\) needs icon, the kind of thing it is: person, schedule, event, request, agent, program, app'),
            (lambda d: d['uses'][0].pop('icon'), 'uses "sms" needs icon'),
            (lambda d: d['picture'][0]['start'].pop('icon'), 'path 1 start needs icon'),
            (lambda d: d['flows'][0]['trigger'].update(icon='cron'), 'trigger needs icon'),
        ]
        for change, message in cases:
            data = copy.deepcopy(self.data)
            change(data)
            self.refused(message, data)
        self.data['flows'][0]['trigger']['icon'] = 'schedule'
        self.assertIn('<div class="flow-head"><div class="node starter pictured">' + ico('schedule'), render(self.data, self.root))

    def test_picture_stays_small_enough_to_take_in(self):
        stop = self.data['picture'][0]['stops'][0]
        cases = [
            (lambda d: d['picture'][0].update(stops=[stop] * 13), '13 boxes; draw at most 12'),
            (lambda d: d.update(picture=[dict(d['picture'][0], title=f'Path {n}') for n in range(4)]), '4 paths; draw at most 3'),
            (lambda d: d.update(picture=d['picture'] * 2), 'more than one path, needs title'),
            (lambda d: d['picture'][0]['stops'][0].update(does=' '.join(['word'] * 21)), '21 words to say what the part does'),
            (lambda d: d['picture'][0]['stops'][0].update(via=' '.join(['word'] * 13)), 'label on the arrow'),
            (lambda d: d['picture'][0]['stops'][0].update(part='warehouse'), 'stop 1 names an unknown part'),
            (lambda d: d['picture'][0]['stops'][0].pop('via'), 'stop 1 needs via'),
            (lambda d: d['picture'][0].update(stops=[]), 'needs stops'),
            (lambda d: d['picture'][0].pop('start'), 'start needs name'),
            (lambda d: d['picture'][0]['stops'][0]['touches'][0].pop('item'), 'naming what it reads there, needs item'),
            (lambda d: d['picture'][0]['stops'][0].update(touches=[{'verb': 'calls', 'part': 'sms'}] * 5), 'touches 5 things; show the 4'),
        ]
        for change, message in cases:
            data = copy.deepcopy(self.data)
            change(data)
            self.refused(message, data)

    def test_flows_stay_short(self):
        step = self.data['flows'][1]['steps'][0]
        cases = [
            (lambda d: d['flows'][1].update(steps=[step] * 8), '8 steps; a flow a reader can hold has at most 7'),
            (lambda d: [flow.update(steps=[step] * 7) for flow in d['flows']] and d['flows'].append(dict(d['flows'][1], id='third')), '21 steps between them'),
            (lambda d: d['flows'][1]['steps'][0].update(touches=[{'verb': 'calls', 'part': 'sms'}] * 4), 'touches 4 things'),
            (lambda d: d['flows'][1]['steps'][0].update(branches=[{'when': 'a', 'then': 'b'}] * 3), '3 branches; show at most 2'),
        ]
        for change, message in cases:
            data = copy.deepcopy(self.data)
            change(data)
            self.refused(message, data)

    def test_page_has_a_ceiling_on_its_words(self):
        self.data['review']['questions'] = [' '.join(['word'] * 300)] * 5
        self.refused('over the 1200 it carries')

    def test_smaller_changes_are_one_line_each(self):
        self.data['also'] = [{'what': 'Cancelling a booking', 'change': 'also cancels its reminder, so a cancelled class sends no text.'}]
        output = render(self.data, self.root)
        self.assertIn('<h3>Smaller changes to what is already there</h3><ul><li><b>Cancelling a booking</b> also cancels its reminder', output)
        self.assertLess(output.index('id="flow-failed-report"'), output.index('class="card also"'))
        self.assertLess(output.index('class="card also"'), output.index('id="data"'))
        self.assertIn('Cancelling a booking', visible_text(self.data))
        self.data['also'][0]['change'] = ' '.join(['word'] * 31)
        self.refused('it is one line, at most 30')
        self.data['also'] = [{'what': 'x', 'change': 'y'}] * 9
        self.refused('also has 9 entries')

    def test_title_is_followed_by_what_is_added_and_what_is_changed(self):
        output = render(self.data, self.root)
        self.assertIn('<p class="tally"><span class="tally-line"><b class="st new">Adds</b> 1 thing to run, 1 store, 1 record, 1 interface</span></p>', output)
        self.store_already_there()
        self.data['interfaces'].append(dict(self.data['interfaces'][0], name='GET /api/bookings', change='Also returns the reminder.'))
        output = render(self.data, self.root)
        self.assertIn('<b class="st new">Adds</b> 1 thing to run, 1 record, 1 interface</span>', output)
        self.assertIn('<b class="st changed">Changes</b> 1 interface</span>', output)
        # A changed store is counted by its records, and by itself only when it lists none.
        self.data['data'][0]['entities'] = []
        self.assertIn('<b class="st changed">Changes</b> 1 store, 1 interface</span>', render(self.data, self.root))

    def test_interfaces_are_one_table_with_new_before_changed(self):
        self.data['interfaces'].insert(0, dict(self.data['interfaces'][0], name='GET /api/bookings', change='Also returns the reminder.'))
        output = render(self.data, self.root)
        table = output[output.index('<article class="card interfaces">'):output.index('id="runs"')]
        self.assertEqual(table.count('<tr><td>'), 2)
        self.assertLess(table.index('POST /api/reminders/{id}/resend</code><span class="st new">New</span>'),
                        table.index('GET /api/bookings</code><span class="st changed">Changed</span>'))
        self.assertIn('<details><summary>Shape</summary>', table)

    def test_step_done_by_another_part_shows_the_handover(self):
        self.data['uses'].append({'id': 'web-app', 'name': 'Web application', 'what': 'Existing service', 'icon': 'service'})
        self.data['flows'][1]['steps'].insert(0, {'text': 'The booking screen saves a booking, as it does today.', 'by': 'web-app', 'existing': True})
        output = render(self.data, self.root)
        flow = output[output.index('id="flow-failed-report"'):]
        handover = '<li class="handoff"><span class="label">Then, in</span><a class="node runner {} pictured" href="#part-{}">'
        first, second = flow.index(handover.format('old', 'web-app')), flow.index(handover.format('new', 'reminder-job'))
        self.assertLess(first, flow.index('The booking screen saves'))
        self.assertLess(flow.index('The booking screen saves'), second)
        self.assertLess(second, flow.index('Email the front desk'))

    def test_touch_on_a_store_names_what_is_read_or_written(self):
        del self.data['flows'][0]['steps'][0]['touches'][0]['item']
        with self.assertRaisesRegex(ValueError, 'naming what it reads there, needs item'):
            render(self.data, self.root)

    def test_existing_part_this_design_changes_is_marked(self):
        self.data['uses'].append({'id': 'web-app', 'name': 'Web application', 'what': 'Existing service', 'icon': 'service', 'change': 'Gains the resend screen.'})
        self.data['flows'][1]['steps'][0]['by'] = 'web-app'
        output = render(self.data, self.root)
        self.assertIn('<a class="node runner changed pictured" href="#part-web-app">' + ico('service') + '<span class="st changed">Changed</span>', output)
        self.assertIn('class="handoff"', output)
        self.assertIn('<span class="st changed">Changed</span> Gains the resend screen.</li>', output)
        self.data['kind'] = 'new-application'
        with self.assertRaisesRegex(ValueError, 'marked as a change'):
            render(self.data, self.root)

    def test_store_states_its_cost_and_a_link_into_another_design_names_it(self):
        self.data['data'][0]['cost'] = 'Under $1 a month.'
        self.data['sources']['later'] = {'path': 'technical-design.md', 'url': 'https://example.org/resend/technical-design.md', 'label': 'Resend design'}
        self.data['data'][0]['refs'] = [{'source': 'later', 'label': 'Data Models'}]
        output = render(self.data, self.root)
        self.assertIn('<span class="fact"><span class="label">Costs</span> Under $1 a month.</span>', output)
        self.assertIn('>Data Models</a> (Resend design)', output)

    def test_without_a_picture_what_the_flows_use_is_still_listed(self):
        self.data['picture'] = {'none': 'One job, drawn below.'}
        output = render(self.data, self.root)
        self.assertNotIn('class="card picture"', output)
        self.assertIn('<p class="none">One job, drawn below.</p>', output)
        self.assertIn('<li id="part-sms"><b>SMS provider</b>', output)

    def test_section_with_nothing_new_says_so(self):
        self.data['interfaces'] = {'none': 'No new interface: the job is started only by its schedule.'}
        output = render(self.data, self.root)
        self.assertIn('<p class="none">No new interface: the job is started only by its schedule.</p>', output)
        self.assertIn('id="interfaces"', output)

    def test_section_is_never_left_out(self):
        for key in SECTIONS:
            for bad in (None, [], {}, {'none': ''}, {'none': 'x', 'more': 'y'}):
                data = copy.deepcopy(self.data)
                if bad is None:
                    del data[key]
                else:
                    data[key] = bad
                self.refused('no section is left off the page', data)

    def test_thin_design_renders_with_every_section_empty(self):
        for key in SECTIONS:
            self.data[key] = {'none': f'Nothing new in {key}.'}
        del self.data['uses']
        output = render(self.data, self.root)
        self.assertEqual(output.count('<p class="none">'), len(SECTIONS))

    def test_existing_steps_only_anchor_a_change(self):
        steps = self.data['flows'][0]['steps']
        steps[0]['existing'] = True
        self.assertIn('<li class="step existing">', render(self.data, self.root))
        self.assertIn('already there', render(self.data, self.root))
        steps[1]['existing'] = True
        self.refused('second existing step in a row')
        steps[1]['existing'] = False
        self.data['kind'] = 'new-application'
        self.refused('nothing existing to anchor to')

    def test_flow_of_only_existing_steps_is_refused(self):
        self.data['flows'][1]['steps'][0]['existing'] = True
        self.refused('only existing steps')

    def test_store_reason_stays_a_clause(self):
        self.data['data'][0]['why'] = ' '.join(['word'] * 21)
        self.refused('House standard')
        self.data['data'][0]['why'] = ' '.join(['word'] * 20)
        validate(self.data, self.root)

    def test_changed_entries_say_what_changes(self):
        self.data['interfaces'][0]['change'] = 'Now also accepts a reminder that was never sent.'
        output = render(self.data, self.root)
        self.assertIn('<span class="st changed">Changed</span>', output)
        self.assertIn('<strong>What changes:</strong> Now also accepts a reminder that was never sent.', output)

    def test_every_entry_points_into_the_design(self):
        for key in SECTIONS:
            if key == 'picture':
                continue
            data = copy.deepcopy(self.data)
            data[key][0]['refs'] = []
            self.refused('needs a reference to the design section', data)
        self.data['runs'][0]['refs'] = [{'source': 'elsewhere', 'label': 'x'}]
        self.refused('unknown source')

    def test_required_fields_and_structure(self):
        cases = [
            (lambda d: d.pop('kind'), 'kind must be one of'),
            (lambda d: d.pop('context'), 'needs context'),
            (lambda d: d['sources'].pop('design'), 'sources needs "design"'),
            (lambda d: d['flows'][0]['trigger'].pop('when'), 'trigger needs when'),
            (lambda d: d['flows'][0].update(steps=[]), 'needs steps'),
            (lambda d: d['flows'][0]['steps'][0].pop('by'), 'needs by'),
            (lambda d: d['flows'][0]['steps'][0]['touches'][0].update(verb='queries'), 'needs verb'),
            (lambda d: d['flows'][0]['steps'][0]['touches'][0].update(part='warehouse'), 'names an unknown part'),
            (lambda d: d['flows'][0]['steps'][0].update(by='Reminder job'), 'done by an unknown part'),
            (lambda d: d['flows'][0]['trigger'].pop('what'), 'trigger needs what'),
            (lambda d: d['flows'][1]['trigger'].pop('starts'), 'trigger needs starts'),
            (lambda d: d['flows'][0]['trigger'].update(starts='nothing'), 'trigger starts an unknown part'),
            (lambda d: d['runs'][0].update(id='app-db'), 'Duplicate part IDs'),
            (lambda d: d['runs'][0].update(id='Reminder Job'), 'Part IDs'),
            (lambda d: d['data'][0].pop('what'), 'needs what'),
            (lambda d: d['data'][0].pop('store'), 'needs store'),
            (lambda d: d['uses'].append({'id': 'queue', 'name': 'Queue', 'what': 'Message queue', 'icon': 'queue'}), 'neither the picture nor a flow touches'),
            (lambda d: d['uses'][0].update(paid='yes'), 'outside and paid are true or false'),
            (lambda d: d['flows'][0]['steps'][2].update(starts='missing'), 'starts an unknown flow'),
            (lambda d: d['flows'][1].update(id='nightly-reminders'), 'Duplicate flow IDs'),
            (lambda d: d['flows'][0].update(id='Nightly'), 'lowercase slugs'),
            (lambda d: d['decisions'][0].pop('cost_to_change'), 'needs cost_to_change'),
            (lambda d: d['runs'][0].pop('watch'), 'needs watch'),
            (lambda d: d['data'][0]['entities'][0]['fields'][0].pop('meaning'), 'needs meaning'),
            (lambda d: d['stack'].pop('standard'), 'stack needs standard'),
            (lambda d: d['review'].pop('verdict'), 'review needs verdict'),
            (lambda d: d['review'].update(questions=['']), 'list of plain statements'),
        ]
        for change, message in cases:
            data = copy.deepcopy(self.data)
            change(data)
            self.refused(message, data)

    def test_new_application_needs_no_context(self):
        self.data['kind'] = 'new-application'
        del self.data['context']
        self.assertIn('<span class="kind">New application</span>', render(self.data, self.root))

    def test_sources_stay_in_the_repository_and_use_https(self):
        data = copy.deepcopy(self.data)
        data['sources']['design']['path'] = '../technical-design.md'
        self.refused('inside the repository', data)
        data = copy.deepcopy(self.data)
        data['sources']['design']['url'] = 'http://example.org/design'
        self.refused('HTTPS address', data)

    def test_review_questions_are_announced_at_the_top(self):
        output = render(self.data, self.root)
        self.assertIn('The design review left 1 question for you', output)
        self.assertLess(output.index('class="asks"'), output.index('id="how-it-works"'))
        self.data['review']['questions'] = []
        self.assertNotIn('class="asks"', render(self.data, self.root))

    def test_stack_departures_are_listed_and_announced_at_the_top(self):
        output = render(self.data, self.root)
        self.assertIn('<h3>Departures</h3><p>None.</p>', output)
        self.assertNotIn('#stack-departures', output)
        self.data['stack']['departures'] = [{'what': 'A managed SMS service', 'because': 'no house standard covers text messages'}]
        output = render(self.data, self.root)
        self.assertIn('<li>A managed SMS service: no house standard covers text messages</li>', output)
        self.assertIn('<a href="#stack-departures">1 departure from the standard</a>', output)
        self.assertLess(output.index('#stack-departures'), output.index('id="how-it-works"'))

    def test_source_without_a_host_is_named_without_a_link(self):
        del self.data['sources']['design']['url']
        output = render(self.data, self.root)
        self.assertIn('<span class="source-links">In the design: Reminder Job</span>', output)
        self.assertIn('Full technical design (<code>technical-design.md</code>)', output)

    def test_store_without_fields_has_no_empty_column(self):
        self.assertIn('<th>Key fields</th>', render(self.data, self.root))
        del self.data['data'][0]['entities'][0]['fields']
        self.assertNotIn('Key fields', render(self.data, self.root))

    def test_new_application_has_nothing_changed(self):
        self.data['kind'] = 'new-application'
        self.data['data'][0]['entities'][0]['change'] = 'Gains a column.'
        self.refused('everything in a new application is new')

    def test_wrong_shapes_are_refused_with_a_message(self):
        cases = [
            (lambda d: d['flows'][0]['steps'].__setitem__(0, 'Find bookings'), 'step 1 needs text'),
            (lambda d: d['flows'][0]['steps'][0].update(touches={'verb': 'reads'}), 'touches is a list of objects'),
            (lambda d: d['flows'][0]['steps'][0].update(existing='false'), 'existing is true or false'),
            (lambda d: d['data'][0].update(entities='reminder'), 'entities is a list of objects'),
            (lambda d: d['stack'].update(departures=['SMS']), 'departures is a list of objects'),
            (lambda d: d['review'].update(not_verified=['a', 'b']), 'not_verified is one plain statement'),
            (lambda d: d['review'].update(changes='one'), 'list of plain statements'),
            (lambda d: d['sources']['design'].pop('label'), 'Source "design" needs label'),
            (lambda d: d['sources']['design'].update(path='missing.md'), 'Source file not found'),
        ]
        for change, message in cases:
            data = copy.deepcopy(self.data)
            change(data)
            self.refused(message, data)

    def test_authored_text_is_escaped_and_never_substituted(self):
        self.data['flows'][0]['steps'][0]['text'] = '<script>alert(1)</script> @@TITLE@@'
        output = render(self.data, self.root)
        self.assertNotIn('<script>alert(1)</script>', output)
        self.assertIn('&lt;script&gt;alert(1)&lt;/script&gt; @@TITLE@@', output)

    def test_page_is_self_contained_and_runs_no_script(self):
        output = render(self.data, self.root)
        self.assertEqual(re.findall(r'<script\b(?![^>]*type="application/json")', output), [])
        self.assertEqual(re.findall(r'<(?:link|img|iframe)\b|\bsrc=|@import|url\((?!#arrow-)', output), [])
        self.assertIn('https://ensomethod.org', output)

    def test_authoring_data_round_trips_through_the_html(self):
        path = self.root / 'class-reminders-technical-design-overview.html'
        path.write_text(render(self.data, self.root))
        self.assertEqual(load_authoring(path), self.data)
        self.assertEqual(authoring_digest(embedded_json(path.read_text(), 'authoring-data')), authoring_digest(self.data))

    def test_visible_text_is_what_shows_with_every_expander_closed(self):
        self.data['review']['changes'] = ['Failed reminders are no longer queued for another try.']
        seen = visible_text(self.data)
        for folded in ('Response:', 'Find every booking', 'The provider refuses a number', 'no longer queued', 'A booking can be cancelled or moved'):
            self.assertNotIn(folded, seen)
        for shown in ('Reminders are sent by one nightly job', 'Nightly reminder run', 'Every booking for tomorrow has exactly one reminder row.', 'Texts each resident who has a class tomorrow'):
            self.assertIn(shown, seen)
        output = render(self.data, self.root)
        self.assertIn('<details id="review-changes"><summary>What the review changed: 1 fix</summary>', output)
        self.assertIn('run the evening before each class.</h3><details><summary>Why, and what changing it later takes</summary><dl class="facts"><dt>Because</dt>', output)

    def test_store_already_there_says_only_what_changes(self):
        del self.data['data'][0]['why']
        self.refused('a store this design adds, needs why')
        del self.data['data'][0]['holds']
        self.refused('a store this design adds, needs holds')
        self.data['data'][0]['change'] = 'Gains one table.'
        output = render(self.data, self.root)
        self.assertNotIn('Why here', output)
        self.data['data'][0]['holds'] = 'Reminders.'
        self.refused('Postgres is already there, so it says only what changes: take off holds and why')
        del self.data['data'][0]['holds']
        self.data['runs'][0]['change'] = 'Also sends email.'
        self.refused('under runs is marked as a change, but runs lists only what this design adds to run')
        del self.data['runs'][0]['change']
        self.assertIn('<li id="part-app-db"><b>Postgres</b><span class="badge">The application database</span><span class="st changed">Changed</span>'
                      '<p class="change-note"><strong>What changes:</strong> Gains one table.</p>', output)

    def test_records_are_one_table_across_stores_with_new_before_changed(self):
        self.data['data'].append({'id': 'cache', 'store': 'Redis', 'what': 'Existing cache', 'icon': 'database', 'change': 'Gains one key.', 'refs': self.data['data'][0]['refs'],
                                  'entities': [{'name': 'sent-today', 'purpose': 'Residents texted today.', 'change': 'Now also counts failures.'}]})
        self.data['data'].reverse()
        output = render(self.data, self.root)
        table = output[output.index('<article class="card records">'):output.index('id="interfaces"')]
        self.assertEqual(output.count('<article class="card records">'), 1)
        self.assertIn('<th>Record</th><th>Stored in</th><th>What it is</th><th>Key fields</th>', table)
        new = '<tr id="item-app-db-reminder"><td><code>reminder</code><span class="st new">New</span></td><td><a href="#part-app-db">Postgres</a></td>'
        changed = '<tr id="item-cache-sent-today"><td><code>sent-today</code><span class="st changed">Changed</span></td><td><a href="#part-cache">Redis</a></td>'
        self.assertLess(table.index(new), table.index(changed))
        self.assertLess(output.index('<li id="part-cache">'), output.index('<article class="card records">'))

    def run_cli(self, *extra):
        source = self.root / 'authoring.json'
        source.write_text(json.dumps(self.data))
        output = self.root / 'class-reminders-technical-design-overview.html'
        return subprocess.run([sys.executable, str(SCRIPT), '--repo-root', str(self.root), '--input', str(source), '--output', str(output), *extra],
                              text=True, capture_output=True)

    def test_build_reports_size_and_freshness_follows_the_design(self):
        built = self.run_cli()
        self.assertEqual(built.returncode, 0, built.stderr)
        self.assertRegex(built.stdout, r'\d+ visible words of at most 1200, about \d+ min to read, and \d+ more in the steps behind their expanders; 2 boxes in the picture; 2 flows, 4 steps, longest step \d+ words; 1 decisions; 1 questions for the reader; sections with nothing new: none')
        self.assertIn('Freshness OK', self.run_cli('--check').stdout)
        (self.root / 'technical-design.md').write_text('# Technical Design: Class reminders\n## Reminder Job\nA job every hour.\n')
        stale = self.run_cli('--check')
        self.assertNotEqual(stale.returncode, 0)
        self.assertIn('STALE', stale.stderr)

    def test_refusal_is_a_message_not_a_traceback(self):
        del self.data['decisions']
        refused = self.run_cli()
        self.assertNotEqual(refused.returncode, 0)
        self.assertTrue(refused.stderr.startswith('Refused: "decisions"'), refused.stderr)
        self.assertNotIn('Traceback', refused.stderr)

    def test_changed_authoring_input_is_stale(self):
        self.run_cli()
        self.data['summary'] = 'A different summary.'
        self.assertIn('STALE', self.run_cli('--check').stderr)


if __name__ == '__main__':
    unittest.main()
