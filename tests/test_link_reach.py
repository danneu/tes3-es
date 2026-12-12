"""Whether a marker opens a topic the line's speaker or quest offers
(tools/links/reach.py, TOOL-0733)."""
import unittest
from types import SimpleNamespace
from typing import Any

from tools.links import reach
from tools.mods import batch as mod_batch, generate


def info(speaker: str = '', journal: str = '', choice: bool = False, local: str = '',
         script: str = '') -> dict[str, Any]:
    filters: list[dict[str, Any]] = []
    if journal:
        filters.append({'filter_type': 'Journal', 'function': 'JournalType', 'id': journal})
    if choice:
        filters.append({'filter_type': 'Function', 'function': 'Choice', 'id': ''})
    if local:
        filters.append({'filter_type': 'Local', 'function': 'VariableCompare', 'id': local})
    return {'speaker_id': speaker, 'filters': filters, 'script_text': script}


def game(topics: dict[str, list[dict[str, Any]]],
         actors: list[dict[str, Any]] | None = None,
         scripts: list[dict[str, Any]] | None = None) -> reach.Reach:
    return reach.Reach.build(
        [({'id': name}, 'Journal' if name.startswith('J_') else 'Topic', infos)
         for name, infos in topics.items()], actors or [], scripts or [])


SPOKEN = reach.Line('musa', frozenset({'j_well'}))


class ReachTests(unittest.TestCase):
    def test_a_topic_of_another_quest_and_speaker_is_not_offered(self) -> None:
        """Wave w01: "@ayudarnos#" in Musa Ashadallit's lines opened the
        "help us" topic of a roadblock quest she has no part in."""
        found = game({'help us': [info('llandesa', 'J_Roadblock'), info('llandesa')]})
        self.assertEqual(found.why('help us', SPOKEN), '')

    def test_the_rules_that_offer_a_topic(self) -> None:
        found = game({
            'debt': [info('talis', 'J_Well')],                # quest
            'tribe': [info('musa', 'J_Other')],               # speaker, any stage
            'ashlanders': [info()],                           # open
            'water': [info('hibdun')],                        # helper of the quest
            'J_Well': [info('hibdun', script='Journal "J_Well" 10')],
            'Mournhold': [info('someone', 'J_Other')],        # a name
            'the Fortuna': [info('someone', 'J_Other')],      # a name past its article
        })
        self.assertEqual({topic: found.why(topic, SPOKEN) for topic in
                          ('debt', 'tribe', 'ashlanders', 'water', 'mournhold', 'the fortuna')},
                         {'debt': 'quest', 'tribe': 'speaker', 'ashlanders': 'open',
                          'water': 'helper', 'mournhold': 'name', 'the fortuna': 'name'})

    def test_a_response_no_plain_click_gives_is_left_out(self) -> None:
        actors = [{'id': 'musa', 'script': 'musa_script'}]
        scripts = [{'id': 'musa_script', 'text': 'begin x\nshort spokeToMusa\nend'}]
        found = game({'reward': [info('musa', choice=True)],
                      'bandit': [info('musa', local='banditVar')],
                      'spoken': [info('musa', local='spokeToMusa')]}, actors, scripts)
        self.assertEqual([found.why(t, SPOKEN) for t in ('reward', 'bandit', 'spoken')],
                         ['', '', 'speaker'])

    def test_a_journal_entry_belongs_to_its_own_journal(self) -> None:
        rec: dict[str, Any] = {'speaker_id': '', 'filters': []}
        entry = reach.line_of(rec, 'J_Well', 'Journal')
        found = game({'debt': [info('talis', 'J_Well')], 'trap': [info('x', 'J_Other')]})
        self.assertEqual((found.why('debt', entry), found.why('trap', entry)), ('quest', ''))

    def test_a_spoken_line_belongs_to_the_journals_it_filters_and_writes(self) -> None:
        rec = {'speaker_id': 'Musa', 'filters': info(journal='J_A')['filters'],
               'script_text': 'SetJournalIndex J_B, 20 ; and\nJournal "J C" 10'}
        self.assertEqual(reach.line_of(rec, 'well', 'Topic'),
                         reach.Line('musa', frozenset({'j_a', 'j_b', 'j c'})))


class ReachProblemsTests(unittest.TestCase):
    """`Loaded.reach_problems`: which markers a batch line fails on."""

    def state(self) -> mod_batch.Loaded:
        state = object.__new__(mod_batch.Loaded)
        state.source = {'r1': {'speaker_id': 'musa', 'filters': []},
                        'r2': {'speaker_id': '', 'filters': [], 'quest_state': ''}}
        state.forms = {}
        state.marked = {'ayudarnos', 'tribu'}
        state.maps = type('Maps', (), {'es_to_en': {'ayudarnos': {'help us'}}})()
        state.reach = game({'help us': [info('llandesa', 'J_Roadblock')],
                            'tribu': [info('musa')]})
        # The English owes no link here; tests/test_mod_lines.py runs the
        # owed path over a real game.
        state.english_links = SimpleNamespace(owed=lambda *_args: set())
        return state

    def found(self, record: str, kind: str) -> generate.Resolved:
        where = generate.Where(record, ('DialogueInfo', 'x', record), 'DialogueInfo', record,
                               'J_Well' if kind == 'Journal' else 'x', kind)
        return generate.Resolved(where, 'text', 'Help us.', generate.OWN, '', None, None)

    def test_an_unoffered_marker_fails_unless_the_note_names_it(self) -> None:
        state, line = self.state(), self.found('r1', 'Topic')
        es = '¿Puedes @ayudarnos#? La @tribu# te lo agradecerá.'
        problems = state.reach_problems(line, es, '')
        self.assertEqual(len(problems), 1)
        self.assertIn("@ayudarnos# opens the topic 'help us'", problems[0])
        self.assertEqual(state.reach_problems(line, es, '@ayudarnos#: she asks for help'), [])

    def test_a_journal_entry_is_judged_and_a_core_topic_is_not(self) -> None:
        state, entry = self.state(), self.found('r2', 'Journal')
        self.assertEqual(len(state.reach_problems(entry, 'Debo @ayudarnos#.', '')), 1)
        self.assertEqual(state.reach_problems(entry, 'Una @forastera#.', ''), [])


if __name__ == '__main__':
    unittest.main()
