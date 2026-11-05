"""Every reason the tree records about one record (tools/tree/reasons.py),
and ctx's fast unescape (tools/edit/ctx.py#unesc)."""
from __future__ import annotations

import random
import tempfile
import unittest
from pathlib import Path

from fixture_layers import Declared, build, write
from tools.edit import ctx
from tools.tree import reasons

ERRATA = ('# type\tid\ttopic\tfield\twas\tnow\twrong\tevidence\tlead\tpfp\n'
          'Npc\tsome npc\t\tnpc_flags.FEMALE\tfalse\ttrue\tShe is called he.\t'
          'Line 7 says she (DEC-0002(1)).\tpfp\tsame\n'
          'DialogueInfo\t100\t\tfilters[0].value.data\t0\t1\tTests 0.\tIts comment says 1.'
          '\t\tours\n'
          'DialogueInfo\t200\tOther\tfilters[0].value.data\t0\t1\tTests 0 there.\t'
          'Only in Other.\t\t\n')
LEADS = ('# version\ttype\ttopic\tid\tcore_id\tfingerprint\tverdict\treason\tnote\n'
         '5.0.7\tDialogueInfo\tHello\t999\t100\t16f1e696d80f\tlog\t\tMapped to 100 (TOOL-0003).\n'
         '5.0.7\tNpc\t\tsome npc\t\t16f1e696d80f\tlog\t\tThe owner ruled it.\n')
LOGS = ('## DEC-0002. Two (2026-01-01)\n\nRule: (1) First item. (2) Second item.\n\n'
        'Why: because.\n\nRejected: the other way.\n\n'
        '## DEC-0005. Mixed (2026-01-01)\n\nRule: (1) One. (2) Two; DEC-0002(1) and (4) hold.\n\n'
        '## DEC-0004. Long (2026-01-01)\n\nRule: ' + 'word ' * 100 + '\n\nRejected: none.\n')
TOOLING = '## TOOL-0003. Three (2026-01-01)\n\nRule: map it.\n\nRejected: by hand.\n'


def reference_unesc(s: str) -> str:
    """align.esc undone one character at a time: the loop unesc replaced."""
    out, i = [], 0
    codes = {"n": "\n", "r": "\r", "t": "\t", "\\": "\\"}
    while i < len(s):
        if s[i] == "\\" and i + 1 < len(s) and s[i + 1] in codes:
            out.append(codes[s[i + 1]])
            i += 2
        else:
            out.append(s[i])
            i += 1
    return "".join(out)


class UnescTest(unittest.TestCase):
    def test_matches_the_character_loop(self) -> None:
        rng = random.Random(7)
        for _ in range(2000):
            s = ''.join(rng.choice('\\ntrxa') for _ in range(rng.randrange(12)))
            self.assertEqual(ctx.unesc(s), reference_unesc(s), repr(s))

    def test_text_without_a_backslash_is_returned_as_is(self) -> None:
        s = 'Hola, ¿qué tal?'
        self.assertIs(ctx.unesc(s), s)


class RegistryTest(unittest.TestCase):
    def test_every_keep_part_is_registered(self) -> None:
        # A new keep file must say how its rows name a record, or None.
        self.assertEqual(sorted(reasons.KEEPS), sorted(reasons.keep_parts()))

    def test_named_reads_each_key_shape(self) -> None:
        self.assertEqual(reasons.named('Book:bk_a'), ('Book', None, 'bk_a'))
        self.assertEqual(reasons.named('Script GnisisDoor'), ('Script', None, 'GnisisDoor'))
        self.assertEqual(reasons.named('DialogueInfo:solstheim:11'),
                         ('DialogueInfo', 'solstheim', '11'))
        # A two-word id is no `Type id`, capitalized or not.
        self.assertEqual(reasons.named('Eno Hlaalu'), (None, None, 'Eno Hlaalu'))
        self.assertEqual(reasons.named('eno hlaalu'), (None, None, 'eno hlaalu'))


class ReasonsTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        self.tree = build(root, Declared('core', masters=['M'], plugins=[('core-es', 'M')]),
                          Declared('mod', parent='core', mod='Mod.esp'), decisions=LOGS)
        write(self.tree.doc('tooling'), TOOLING)
        write(self.tree.place('core', 'errata'), ERRATA)
        write(self.tree.place('core', 'pfp-leads'), LEADS)
        write(self.tree.place('core', 'audience-keep'),
              '# id\ttopic\tspanish\tnote\n100\tHello\tHola.\tNo sex word.\n'
              '100\tOther\tHola.\tA row on the other topic.\n')
        write(self.tree.place('core', 'typography-keep'),
              '# rule\trecord\tnote\nmarks\tDialogueInfo:100\tA bare mark (DEC-0009).\n')
        write(self.tree.place('core', 'esm-drift-keep'),
              '# type\tid\tfield\tnote\nNpc\t100\t*\tAn Npc of the same id.\n')
        write(self.tree.place('core', 'variety-keep'), 'DialogueInfo:100 # archaic\n')
        write(self.tree.place('mod', 'clash-keep'),
              '# layer\trecord\tpin\tnote\n'
              'core\tDialogueInfo:hello:100\t0123456789abcdef\tThe mod holds it.\n')
        self.found = reasons.Reasons(self.tree)

    def test_a_line_gathers_its_rows_from_every_file_and_layer(self) -> None:
        found = self.found.of('DialogueInfo', '100', 'Hello')
        self.assertEqual([row.wrong for row in found.errata], ['Tests 0.'])
        self.assertEqual([entry.id for entry in found.leads], ['999'])
        self.assertEqual([(row.part, row.layer) for row in found.keeps],
                         [('typography-keep', 'core'), ('audience-keep', 'core'),
                          ('variety-keep', 'core'), ('clash-keep', 'mod')])
        self.assertEqual(self.found.problems, [])

    def test_type_and_topic_narrow_the_rows(self) -> None:
        npc = self.found.of('Npc', '100')
        self.assertEqual([row.part for row in npc.keeps], ['esm-drift-keep'])
        self.assertFalse(npc.errata)
        other = self.found.of('DialogueInfo', '200', 'Hello')
        self.assertFalse(other.errata)
        self.assertEqual(len(self.found.of('DialogueInfo', '200', 'other').errata), 1)

    def test_a_female_twin_shows_its_male_lines_rows(self) -> None:
        found = self.found.of('DialogueInfo', '100F', 'Hello', male='100')
        self.assertEqual([row.id for row in found.errata], ['100'])
        self.assertEqual([entry.target for entry in found.leads], ['100'])
        # Of the male line's keep rows, only a record list's covers the twin.
        self.assertEqual([row.part for row in found.keeps], ['variety-keep'])

    def test_cites_are_resolved_once_with_their_items(self) -> None:
        found = self.found.of('Npc', 'some npc')
        cites = self.found.cites(['DEC-0002(2) and DEC-0009', *found.texts(), 'DEC-NNNN'])
        self.assertEqual([(c.token, c.items, c.entry is not None) for c in cites],
                         [('DEC-0002', ('2', '1'), True), ('DEC-0009', (), False)])
        text = '\n'.join(reasons.lines(found, cites))
        self.assertIn('Rule: (2) Second item. (1) First item.', text)
        self.assertIn('Rejected: the other way.', text)
        self.assertIn('DEC-0009: dead', text)

    def test_another_entrys_item_number_does_not_split_a_rule(self) -> None:
        rule = self.found.logs.entries['DEC-0005'].rule
        self.assertEqual(reasons.rule_items(rule, ('2',)), '(2) Two; DEC-0002(1) and (4) hold.')
        self.assertEqual(reasons.rule_items(rule, ('4',)), rule)
        self.assertEqual(reasons.rule_items('No items here.', ('1',)), 'No items here.')

    def test_long_rules_are_cut_unless_full(self) -> None:
        cites = self.found.cites(['DEC-0004'])
        short = '\n'.join(reasons.lines(reasons.Found(), cites))
        whole = '\n'.join(reasons.lines(reasons.Found(), cites, full=True))
        self.assertIn('[--full for all]', short)
        self.assertNotIn('[--full for all]', whole)
        self.assertLessEqual(max(len(line) for line in whole.split('\n')), reasons.WIDTH)

    def test_sections_print_only_with_content(self) -> None:
        self.assertEqual(reasons.lines(self.found.of('Book', 'none'), []), [])
        labels = [line for line in reasons.lines(self.found.of('Npc', 'some npc'),
                                                 self.found.cites(['TOOL-0003']))
                  if not line.startswith(' ')]
        self.assertEqual(labels, ['errata:', 'pfp-lead:', 'cites:'])

    def test_bundle_holds_the_same_reasons(self) -> None:
        found = self.found.of('DialogueInfo', '100', 'Hello')
        out = reasons.bundle(found, self.found.cites(found.texts()))
        self.assertEqual(sorted(out), ['cites', 'errata', 'keeps', 'pfp_leads'])
        self.assertEqual([c['token'] for c in out['cites']], ['TOOL-0003', 'DEC-0009'])
        self.assertEqual([row['pfp'] for row in out['errata']], ['ours'])

    def test_an_errata_row_shows_how_it_relates_to_pfp(self) -> None:
        # TOOL-0556: the `pfp` column, and an empty one as not judged.
        shown = {iid: next(line for line in reasons.lines(self.found.of(kind, iid, topic), [])
                           if 'errata.tsv' in line)
                 for kind, iid, topic in (('Npc', 'some npc', ''),
                                          ('DialogueInfo', '100', 'Hello'),
                                          ('DialogueInfo', '200', 'Other'))}
        self.assertIn('lead pfp  PfP: same fix)', shown['some npc'])
        self.assertIn('PfP: no fix, ours applies)', shown['100'])
        self.assertIn('PfP: not judged yet)', shown['200'])


if __name__ == '__main__':
    unittest.main()


class CheckTest(unittest.TestCase):
    """The `reasons` gate (tools/checks/reasons.py)."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.tree = build(Path(temporary.name),
                          Declared('core', masters=['M'], plugins=[('core-es', 'M')]),
                          Declared('mod', parent='core', mod='Mod.esp'))
        write(self.tree.place('core', 'errata'), ERRATA)
        write(self.tree.place('core', 'pfp-leads'), LEADS)
        write(self.tree.place('core', 'variety-keep'), 'DialogueInfo:100 # archaic\n')
        write(self.tree.place('core', 'spell-allow'), 'palabra # valid Spanish word\n')

    def test_a_tree_whose_rows_all_say_why_passes(self) -> None:
        from tools.checks import reasons as gate
        self.assertEqual(gate.check(self.tree), ([], 7))

    def test_each_kind_of_missing_reason_fails(self) -> None:
        from tools.checks import reasons as gate
        write(self.tree.place('core', 'errata'),
              ERRATA.replace('Its comment says 1.', ' ').replace('Tests 0 there.', ''))
        write(self.tree.place('core', 'pfp-leads'),
              LEADS.replace('The owner ruled it.', ''))
        write(self.tree.place('core', 'variety-keep'), 'DialogueInfo:100\n')
        write(self.tree.place('mod', 'clash-keep'),
              '# layer\trecord\tpin\tnote\ncore\tDialogueInfo:hello:100\t0123456789abcdef\t \n')
        write(self.tree.place('core', 'link-keep'), '100\tHello\twhy\n')
        write(self.tree.place('core', 'spell-allow'), 'palabra\n')
        write(self.tree.place('mod', 'spell-allow'), 'vocablo #\n')
        problems, _rows = gate.check(self.tree)
        def rel(layer: str, part: str) -> str:
            return str(self.tree.place(layer, part).relative_to(self.tree.root))
        errata = rel('core', 'errata')
        self.assertEqual([p.split(': ', 1)[1] for p in problems], [
            f'{errata}:3: DialogueInfo 100 filters[0].value.data: empty evidence',
            f'{errata}:4: DialogueInfo 200 filters[0].value.data: empty wrong',
            f'{rel("core", "pfp-leads")}:3: Npc some npc: empty note',
            f'{rel("core", "link-keep")}: 1 rows before any header naming a `note` column',
            f'{rel("core", "variety-keep")}:1: DialogueInfo:100: empty note',
            f'{rel("core", "spell-allow")}:1: palabra: empty note',
            f'{rel("mod", "spell-allow")}:1: vocablo: empty note',
            f'{rel("mod", "clash-keep")}:2: core DialogueInfo:hello:100: empty note'])

    def test_the_runner_gates_on_the_count(self) -> None:
        from tools.checks import runner
        self.assertEqual(runner.metrics('reasons', 'reasons: 0 problems, 6 rows\n', ''),
                         ({'problems': 0}, True))
        self.assertFalse(runner.metrics('reasons', 'reasons: 2 problems, 6 rows\n', '')[1])
        self.assertIn('reasons', runner.commands_for('core'))
