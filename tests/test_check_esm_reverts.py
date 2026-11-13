"""The drift check: every non-text value of the plugins equals the masters."""
import collections
from pathlib import Path
import tempfile
import unittest
from unittest import mock
from typing import Any

from tools.checks import check_esm_reverts as drift  # noqa: E402
from tools.tree import keeps  # noqa: E402

Record = dict[str, Any]
Layer = drift.Layer


def master(name: str, recs: list[Record], masters: list[str] | None = None) -> Layer:
    return Layer(name, masters or [], recs)


def plugin(recs: list[Record], masters: list[str] | None = None) -> Layer:
    return Layer('Morrowind (es).esp', masters or ['Morrowind.esm'], recs)


def fields(findings: list[drift.Finding]) -> list[tuple[str, str, str]]:
    return [(f.type, f.id, f.field) for f in findings]


def gmst(gid: str, value: Any) -> Record:
    kind = 'String' if isinstance(value, str) else 'Integer'
    return {'type': 'GameSetting', 'id': gid, 'value': {'type': kind, 'data': value}}


def npc(**over: Any) -> Record:
    rec: Record = {'type': 'Npc', 'id': 'goris', 'name': 'Goris', 'mesh': 'b\\base_anim.nif',
                   'class': 'Guard', 'ai_data': {'fight': 90}, 'travel_destinations': []}
    rec.update(over)
    return rec


def script(text: str, **over: Any) -> Record:
    rec: Record = {'type': 'Script', 'id': 'S', 'header': {'num_shorts': 0, 'bytecode_length': 4},
                   'variables': '', 'bytecode': 'AAAA', 'text': text}
    rec.update(over)
    return rec


def run_records(masters: list[Layer], ours: list[Record],
                cells: drift.CellPairs = drift.NO_CELLS,
                tally: 'collections.Counter[str] | None' = None) -> list[drift.Finding]:
    return drift.check_records(masters, [plugin(ours)], drift.Renames({}, cells), tally)


# Cell renames as a mod layer's maps pair them until roadmap C2
# (tools/mods/renames.py#Maps.cell_pairs).
CELLS = drift.CellPairs(lambda: [
    ('Balmora, Guild of Mages', 'Balmora, Gremio de Magos'),
    ('Dren Plantation', 'Plantación Dren'), ('Ghostgate', 'Puerta Espiritual'),
    ('Raven Rock, Bar', 'Roca del Cuervo, Bar'),
    ('Ebonheart, Grand Council Chambers', 'Ebonheart, Cámaras del Gran Consejo')])


def interior(name: str, refs: list[Record], deleted: bool = False, **over: Any) -> Record:
    rec: Record = {'type': 'Cell', 'flags': 'DELETED' if deleted else '', 'name': name,
                   'data': {'flags': 'IS_INTERIOR', 'grid': [0, 0]}, 'water_height': 0.0,
                   'atmosphere_data': {'fog_density': 1.0}, 'references': refs}
    rec.update(over)
    return rec


def ref(index: int, obj: str, at: tuple[float, float, float], mast: int = 0, **over: Any) -> Record:
    rec: Record = {'mast_index': mast, 'refr_index': index, 'id': obj,
                   'translation': list(at), 'rotation': [0.0, 0.0, 0.0]}
    rec.update(over)
    return rec


def topic(tid: str, kind: str = 'Topic') -> Record:
    return {'type': 'Dialogue', 'id': tid, 'dialogue_type': kind}


def info(iid: str, prev: str = '', **over: Any) -> Record:
    rec: Record = {'type': 'DialogueInfo', 'id': iid, 'prev_id': prev, 'next_id': '',
                   'data': {'dialogue_type': 'Topic', 'disposition': 0, 'speaker_rank': -1,
                            'speaker_sex': 'Any', 'player_rank': -1},
                   'speaker_id': 'npc', 'speaker_race': '', 'speaker_class': '', 'speaker_faction': '',
                   'speaker_cell': '', 'player_faction': '', 'sound_path': '', 'text': 'Hello.',
                   'filters': [], 'script_text': ''}
    rec.update(over)
    return rec


def run_dialogue(en: list[Record], es: list[Record], es_to_en: dict[str, set[str]] | None = None,
                 cells: drift.CellPairs = drift.NO_CELLS,
                 tally: 'collections.Counter[str] | None' = None) -> list[drift.Finding]:
    return drift.check_dialogue([master('Morrowind.esm', en)], [plugin(es)], {}, es_to_en or {},
                                cells, tally)


class RecordTests(unittest.TestCase):
    def test_id_gmst_differing_from_last_master_is_flagged(self) -> None:
        mw = master('Morrowind.esm', [gmst('sMagicFabricantID', 'Fabricant_summon')])
        found = run_records([mw], [gmst('sMagicFabricantID', 'Fabricant')])
        self.assertEqual(fields(found), [('GameSetting', 'smagicfabricantid', '.value.data')])

    def test_translated_label_gmst_is_not_flagged(self) -> None:
        mw = master('Morrowind.esm', [gmst('sAcrobat', 'Acrobat'), {'type': 'Class', 'id': 'Acrobat'}])
        self.assertEqual(run_records([mw], [gmst('sAcrobat', 'Acróbata')]), [])

    def test_record_defined_by_one_master_is_compared(self) -> None:
        bm = master('Bloodmoon.esm', [{'type': 'MagicEffect', 'effect_id': 'SummonWolf', 'cast_visual': ''}])
        found = run_records([master('Morrowind.esm', []), master('Tribunal.esm', []), bm],
                            [{'type': 'MagicEffect', 'effect_id': 'SummonWolf', 'cast_visual': 'VFX_ConjureCast'}])
        self.assertEqual(fields(found), [('MagicEffect', 'summonwolf', '.cast_visual')])

    def test_any_non_text_difference_is_flagged_not_only_reverts(self) -> None:
        found = run_records([master('Morrowind.esm', [npc()])], [npc(ai_data={'fight': 30}, name='Goris el Rey')])
        self.assertEqual(fields(found), [('Npc', 'goris', '.ai_data.fight')])
        self.assertFalse(found[0].revert)

    def test_revert_subtype_still_reported(self) -> None:
        mw = master('Morrowind.esm', [npc(**{'class': 'Pauper'})])
        tr = master('Tribunal.esm', [npc()])
        found = run_records([mw, tr], [npc(**{'class': 'Pauper'})])
        self.assertEqual(len(found), 1)
        self.assertTrue(found[0].revert)

    def test_script_string_change_is_not_flagged(self) -> None:
        mw = master('Morrowind.esm', [script('MessageBox "Hello"\nChoice Yes 1 No 2')])
        ours = script('MessageBox "Hola"\nChoice "Sí" 1 "No" 2  ; comentario')
        self.assertEqual(run_records([mw], [ours]), [])

    def test_script_logic_change_is_flagged(self) -> None:
        mw = master('Morrowind.esm', [script('if ( x == 1 )\nset x to 0\nendif')])
        found = run_records([mw], [script('if ( x == 1 )\nendif')])
        self.assertIn(('Script', 's', '.text(logic)'), fields(found))
        added = run_records([mw], [script('if ( x == 1 )\nset x to 0\nendif', header={'num_shorts': 1, 'bytecode_length': 4})])
        self.assertEqual(fields(added), [('Script', 's', '.header.num_shorts')])

    def test_bytecode_difference_is_ignored(self) -> None:
        mw = master('Morrowind.esm', [script('set x to 1')])
        ours = script('set x to 1', bytecode='BBBBBB', header={'num_shorts': 0, 'bytecode_length': 6})
        self.assertEqual(run_records([mw], [ours]), [])

    def test_id_and_mesh_case_is_ignored(self) -> None:
        mw = master('Morrowind.esm', [npc()])
        self.assertEqual(run_records([mw], [npc(id='Goris', mesh='B/Base_Anim.NIF', **{'class': 'guard'})]), [])

    def test_record_without_master_is_flagged_unless_kept(self) -> None:
        found = run_records([master('Morrowind.esm', [])], [script('set x to 1', id='PfP_umbraScript')])
        self.assertEqual(fields(found), [('Script', 'pfp_umbrascript', '<record>')])


class KeepTests(unittest.TestCase):
    def keeps(self, rows: str) -> keeps.Keeps:
        handle = tempfile.NamedTemporaryFile('w', suffix='.tsv', delete=False, encoding='utf-8')
        handle.write('# type\tid\tfield\tnote\n' + rows)
        handle.close()
        self.addCleanup(Path(handle.name).unlink)
        return keeps.read(handle.name, drift.KEEP_COLUMNS, wildcard=('field',))

    def test_keep_row_excuses_a_finding(self) -> None:
        kept = self.keeps('DialogueInfo\t613064632292223605\t.script_text(logic)\tDECISIONS NNN\n')
        finding = drift.Finding('DialogueInfo', '613064632292223605', '.script_text(logic)', '', '')
        self.assertIsNotNone(kept.match((finding.type.lower(), finding.id.lower(), finding.field.lower())))

    def test_stale_keep_row_fails(self) -> None:
        kept = self.keeps('Script\tgone\t*\tDECISIONS NNN\n')
        self.assertEqual(len(kept.stale(set())), 1)


class CellTests(unittest.TestCase):
    def test_clone_missing_vanilla_reference_is_flagged(self) -> None:
        # An expansion adds a reference to a renamed base-game cell.
        mw = master('Morrowind.esm', [interior('Facility Cavern', [ref(1, 'rock', (1, 2, 3))])])
        tr = master('Tribunal.esm', [interior('Facility Cavern', [ref(26303, 'teleport_enabler', (5, 5, 5))])],
                    ['Morrowind.esm'])
        es = plugin([interior('Facility Cavern', [ref(1, 'rock', (0, 0, 0), 1, deleted=True)], deleted=True),
                     interior('Complejo Caverna', [ref(1, 'rock', (1, 2, 3))])])
        clone = drift.clone_map([mw, tr], [es])
        self.assertEqual(clone, {'facility cavern': 'complejo caverna'})
        found = drift.check_cells([mw, tr], [es], clone, None, None,
                                  drift.CellPairs(lambda: clone.items()))
        self.assertEqual(len(found), 1)
        self.assertIn('Tribunal.esm#26303 teleport_enabler', found[0].field)

    def test_reference_override_field_change_is_flagged(self) -> None:
        mw = master('Morrowind.esm', [interior('Guard Quarters', [ref(5, 'door', (1, 1, 1), lock_level=50)])])
        es = plugin([interior('Guard Quarters', [ref(5, 'door', (1, 1, 1), 1, owner='hlaalu guard')])])
        found = drift.check_cells([mw], [es], {})
        self.assertEqual(sorted(f.field for f in found),
                         ['Morrowind.esm#5 door.lock_level', 'Morrowind.esm#5 door.owner'])

    def test_far_exterior_reference_move_is_flagged(self) -> None:
        # At coordinates near 1e5, a move of a few units must still show; a
        # value written with more digits than a float32 holds must not.
        far = (98304.0, -65536.0, 512.0)
        mw = master('Morrowind.esm', [interior('Vos', [ref(7, 'crate', far)])])
        moved = plugin([interior('Vos', [ref(7, 'crate', (98304.0 + 4.0, -65536.0, 512.0), 1)])])
        self.assertEqual(len(drift.check_cells([mw], [moved], {})), 1)
        same = plugin([interior('Vos', [ref(7, 'crate', (98304.000001, -65536.0, 512.0), 1)])])
        self.assertEqual(drift.check_cells([mw], [same], {}), [])

    def test_clone_pathgrid_must_equal_english_grid(self) -> None:
        grid = {'type': 'PathGrid', 'cell': 'Eggmine', 'data': {'grid': [0, 0], 'granularity': 1024,
                                                               'point_count': 1},
                'points': [{'location': [0, 0, 0]}]}
        mw = master('Morrowind.esm', [interior('Eggmine', [ref(1, 'egg', (1, 1, 1))]), grid])
        es_grid = dict(grid, cell='Mina', points=[{'location': [9, 9, 9]}])
        es = plugin([interior('Eggmine', [], deleted=True), interior('Mina', [ref(1, 'egg', (1, 1, 1))]), es_grid])
        found = drift.check_cells([mw], [es], {'eggmine': 'mina'}, None, None,
                                  drift.CellPairs(lambda: [('Eggmine', 'Mina')]))
        self.assertEqual(fields(found), [('PathGrid', 'int:eggmine -> mina', '<grid>')])

    def test_ref_diff_reads_past_its_equal_fast_path(self) -> None:
        # The fast path returns no leaf only where the walk finds none.
        van = {'id': 'door', 'refr_index': 5, 'mast_index': 1, 'translation': [1, 2, 3],
               'destination': {'cell': 'Hall', 'translation': [0, 0, 0]}}
        same = dict(van, id='DOOR', mast_index=0, object_count=1, _note='x')
        self.assertEqual(drift.ref_diff(same, van), [])
        renamed = dict(van, destination={'cell': 'Sala', 'translation': [0, 0, 0]})
        self.assertEqual(drift.ref_diff(renamed, van), [])
        moved = dict(van, translation=[1, 2, 4], destination={'cell': 'Sala',
                                                              'translation': [0, 0, 1]})
        self.assertEqual(drift.ref_diff(moved, van),
                         [('.destination.translation', [0, 0, 1], [0, 0, 0]),
                          ('.translation', [1, 2, 4], [1, 2, 3])])
        self.assertEqual(drift.ref_diff(dict(van, object_count=2), van),
                         [('.object_count', 2, '<missing>')])
        # Not equal, yet the walk's own rules find no leaf.
        self.assertEqual(drift.ref_diff(van, dict(van, _flag=1)), [])
        self.assertEqual(drift.ref_diff(dict(van, translation=[1, 2, 3.00000001]), van), [])

    def test_interior_grid_is_ignored(self) -> None:
        mw = master('Morrowind.esm', [interior('Hall', [], data={'flags': 'IS_INTERIOR', 'grid': [123, 456]})])
        es = plugin([interior('Hall', [])])
        self.assertEqual(drift.check_cells([mw], [es], {}), [])


class DialogueTests(unittest.TestCase):
    def test_info_filter_change_is_flagged(self) -> None:
        journal = {'index': 0, 'filter_type': 'Journal', 'function': 'JournalType', 'comparison': 'Less',
                   'id': 'MV_BountyHunter', 'value': {'type': 'Integer', 'data': 110}}
        found = run_dialogue([topic('secret'), info('1')], [topic('secret'), info('1', filters=[journal])])
        self.assertEqual(fields(found), [('DialogueInfo', '1', '.filters')])

    def test_info_order_change_is_flagged(self) -> None:
        en = [topic('t'), info('1'), info('2', '1'), info('3', '2')]
        es = [topic('t'), info('1'), info('3', '1'), info('2', '3')]
        found = run_dialogue(en, es)
        self.assertEqual([f.field for f in found], ['.prev_id(order)'])

    def test_speaker_sex_split_pair_is_excused(self) -> None:
        en = [topic('t'), info('1')]
        male = info('1', data=dict(info('1')['data'], speaker_sex='Male'))
        female = info('1f', '1', data=dict(info('1')['data'], speaker_sex='Female'), text='Hola, señora.')
        self.assertEqual(run_dialogue(en, [topic('t'), male, female]), [])

    @staticmethod
    def pc(value: int, slot: int = 0) -> Record:
        return {'index': slot, 'filter_type': 'Function', 'function': 'PcSex', 'comparison': 'Equal',
                'id': '', 'value': {'type': 'Integer', 'data': value}}

    def test_player_sex_split_pair_is_excused(self) -> None:
        en = [topic('t'), info('1', next_id='2'), info('2', '1')]
        male = info('1', filters=[self.pc(0)], next_id='1F')
        female = info('1F', '1', filters=[self.pc(1)], next_id='2', text='Hola, forastera.')
        self.assertEqual(run_dialogue(en, [topic('t'), male, female, info('2', '1F')]), [])

    def test_player_sex_split_of_a_speaker_sex_pair_is_excused(self) -> None:
        en = [topic('t'), info('1')]
        male, fem = (dict(info('1')['data'], speaker_sex=s) for s in ('Male', 'Female'))
        chain = [info('1', data=male, filters=[self.pc(0)]),
                 info('1F', '1', data=male, filters=[self.pc(1)]),
                 info('9', '1F', data=fem, filters=[self.pc(0)]),
                 info('9F', '9', data=fem, filters=[self.pc(1)])]
        self.assertEqual(run_dialogue(en, [topic('t')] + chain), [])

    def test_a_pc_sex_filter_without_its_twin_is_flagged(self) -> None:
        cases = {'no twin': [info('1', filters=[self.pc(0)])],
                 'twin out of place': [info('1', filters=[self.pc(0)]), info('2', '1'),
                                       info('1F', '1', filters=[self.pc(1)])]}
        for name, es in cases.items():
            with self.subTest(name):
                found = run_dialogue([topic('t'), info('1'), info('2', '1')], [topic('t')] + es)
                self.assertIn(('DialogueInfo', '1', '.filters'), fields(found))

    def test_a_split_in_a_topic_that_shares_an_info_id_is_excused(self) -> None:
        # Regression (STATUS A341): Bethesda reused INFO ids in two topics, and
        # a split in "unirte a la Casa Hlaalu" read as drift because the
        # check keyed each plugin's infos by id alone.
        other = info('1', speaker_id='ajira', filters=[self.pc(1)])
        en = [topic('a'), info('1'), info('2', '1'), topic('b'), other]
        es = [topic('a'), info('1', filters=[self.pc(0)], next_id='1F'),
              info('1F', '1', filters=[self.pc(1)], text='Hola, forastera.'),
              info('2', '1F'), topic('b'), other]
        self.assertEqual(run_dialogue(en, es), [])

    def test_a_twin_inherits_its_male_lines_journal_excuse(self) -> None:
        # Regression (ps-p3 prep): vanilla's 1882929519273112565 writes the
        # undefined index mv_slavemule 40; the male line was excused through
        # its English partner, but its twin had none and was flagged.
        entry = info('j10', data=dict(info('x')['data'], dialogue_type='Journal', disposition=10))
        script = 'Journal "MV_SlaveMule" 40'
        en = [topic('MV_SlaveMule', 'Journal'), entry, topic('t'), info('1', script_text=script)]
        es = [topic('MV_SlaveMule', 'Journal'), entry, topic('t'),
              info('1', filters=[self.pc(0)], next_id='1F', script_text=script),
              info('1F', '1', filters=[self.pc(1)], text='Hola, forastera.', script_text=script)]
        self.assertEqual(run_dialogue(en, es), [])

    def test_a_split_male_line_keeps_its_own_topics_partner(self) -> None:
        # Regression (ps-p3 prep): 19449303251641231983 sits in two Sanguine
        # topics with different item filters. Its PcSex slot made both English
        # lines differ by one filter, the tie went to the other topic, and its
        # item filter read as drift.
        def item(name: str) -> Record:
            return {'index': 0, 'filter_type': 'Item', 'function': 'ItemType',
                    'comparison': 'GreaterEqual', 'id': name, 'value': {'type': 'Integer', 'data': 1}}
        belt, glove = [item('belt')], [item('glove')]
        en = [topic('a'), info('1', filters=belt), topic('b'), info('1', filters=glove)]
        split = [dict(glove[0]), dict(self.pc(0), index=1)]
        es = [topic('a'), info('1', filters=belt), topic('b'),
              info('1', filters=split, next_id='1F'),
              info('1F', '1', filters=[glove[0], dict(self.pc(1), index=1)], text='Hola, forastera.')]
        self.assertEqual(run_dialogue(en, es), [])

    def test_the_partner_is_the_line_with_the_fewest_differences_across_topics(self) -> None:
        # TOOLING 395: Bethesda shipped 389879302635925829 under "pilgrimage"
        # and the typo "pligrimage"; the Spanish line pairs with whichever
        # English line it matches, not with its own topic's.
        en = [topic('pilgrimage'), info('1', speaker_id='a'), topic('pligrimage'), info('1', speaker_id='b')]
        es = [topic('pilgrimage'), info('1', speaker_id='b')]
        self.assertEqual(run_dialogue(en, es), [])

    def test_a_line_a_later_plugin_moves_between_the_halves_is_flagged(self) -> None:
        en = [topic('t'), info('1'), info('2', '1')]
        es = [topic('t'), info('1', filters=[self.pc(0)], next_id='1F'),
              info('1F', '1', filters=[self.pc(1)], text='Hola, forastera.'), info('2', '1F')]
        later = Layer('Tribunal (es).esp', ['Morrowind.esm'], [topic('t'), info('2', '1')])
        found = drift.check_dialogue([master('Morrowind.esm', en)], [plugin(es), later], {}, {})
        self.assertEqual(fields(found), [('DialogueInfo', '1', '.prev_id(split)')])

    def test_a_later_master_line_after_the_male_line_stays_after_the_twin(self) -> None:
        # The ps-p2 shape: Tribunal chains its own line after a Morrowind line
        # that is split. The twin is new, so the engine puts it right after
        # its male line, and the Tribunal line, at its master's prev_id, stays.
        en = [topic('t'), info('1'), info('2', '1')]
        tr = [topic('t'), info('3', '1')]
        es = [topic('t'), info('1', filters=[self.pc(0)], next_id='1F'),
              info('1F', '1', filters=[self.pc(1)], text='Hola, forastera.'), info('2', '1')]
        masters = [master('Morrowind.esm', en), master('Tribunal.esm', tr, ['Morrowind.esm'])]
        later = Layer('Tribunal (es).esp', ['Morrowind.esm', 'Tribunal.esm'], tr)
        self.assertEqual(drift.check_dialogue(masters, [plugin(es), later], {}, {}), [])

    def test_lone_speaker_sex_change_is_flagged(self) -> None:
        male = info('1', data=dict(info('1')['data'], speaker_sex='Male'))
        found = run_dialogue([topic('t'), info('1')], [topic('t'), male])
        self.assertEqual(fields(found), [('DialogueInfo', '1', '.data.speaker_sex')])

    def test_journal_index_written_by_script_must_exist(self) -> None:
        # The A1_6 index 70 case: no entry carries it.
        entry = info('j45', data=dict(info('x')['data'], dialogue_type='Journal', disposition=45))
        en = [topic('A1_6', 'Journal'), entry, topic('t'), info('1', script_text='Journal "A1_6" 45')]
        es = [topic('A1_6', 'Journal'), entry, topic('t'), info('1', script_text='Journal "A1_6" 70')]
        found = run_dialogue(en, es)
        self.assertIn(('DialogueInfo', '1', '.script_text(journal)'), fields(found))

    def test_a_link_naming_no_info_is_flagged(self) -> None:
        # research/1/F19: the Correccion Quests fold dropped quest-name infos
        # and left their neighbours' links naming them.
        en = [topic('t'), info('1', next_id='2'), info('2', '1')]
        cases = {'next_id': [info('1', next_id='2'), info('2', '1', next_id='9')],
                 'prev_id': [info('1', next_id='2'), info('2', '9')]}
        for f, es in cases.items():
            with self.subTest(f):
                found = run_dialogue(en, [topic('t')] + es)
                self.assertIn(('DialogueInfo', '2', f'.{f}(link)'), fields(found))

    def test_a_link_into_another_topic_is_flagged(self) -> None:
        en = [topic('a'), info('1'), topic('b'), info('2')]
        es = [topic('a'), info('1', next_id='2'), topic('b'), info('2')]
        self.assertEqual(fields(run_dialogue(en, es)), [('DialogueInfo', '1', '.next_id(link)')])

    def test_a_link_to_a_later_masters_info_is_not_flagged(self) -> None:
        # Morrowind (es) links to infos Tribunal.esm adds, which load first in
        # both engines (F19).
        en = [topic('t'), info('1')]
        tr = [topic('t'), info('3', '1')]
        masters = [master('Morrowind.esm', en), master('Tribunal.esm', tr, ['Morrowind.esm'])]
        found = drift.check_dialogue(masters, [plugin([topic('t'), info('1', next_id='3')])], {}, {})
        self.assertNotIn('.next_id(link)', [f.field for f in found])

    def test_info_without_english_partner_is_flagged(self) -> None:
        found = run_dialogue([topic('t'), info('1')], [topic('t'), info('1'), info('2', '1')])
        self.assertEqual(fields(found), [('DialogueInfo', '2', '<info>')])

    def test_registry_map_reads_topics_tsv(self) -> None:
        handle = tempfile.NamedTemporaryFile('w', suffix='.tsv', delete=False, encoding='utf-8')
        handle.write('Morrowind\tTopic\tfuture rewards\tfuturos incentivos\t\n'
                     'Tribunal\tTopic\tfuture rewards\t\tno Spanish record of its own\n')
        handle.close()
        self.addCleanup(Path(handle.name).unlink)
        self.assertEqual(dict(drift.registry_map(handle.name)), {'futuros incentivos': {'future rewards'}})

    def test_renamed_topic_order_is_compared(self) -> None:
        en = [topic('future rewards'), info('1'), info('2', '1')]
        es = [topic('futuros incentivos'), info('2'), info('1', '2')]
        found = run_dialogue(en, es, {'futuros incentivos': {'future rewards'}})
        self.assertEqual([f.field for f in found], ['.prev_id(order)'])

    def test_renamed_topic_pairs_through_the_registry(self) -> None:
        en = [topic('future rewards'), info('1', script_text='AddTopic "future rewards"')]
        es = [topic('futuros incentivos'), info('1', script_text='AddTopic "futuros incentivos"', text='Hola.')]
        self.assertEqual(run_dialogue(en, es, {'futuros incentivos': {'future rewards'}}), [])


class ScriptIdTests(unittest.TestCase):
    RENAMES = drift.Renames({'escultor': {'sculptor'}}, CELLS)

    def test_line_ids_reads_roles_and_skips_visible_text(self) -> None:
        text = ('"Falco"->MessageBox "Hola %s" "Sí"\n'
                'Say "vo\\a.mp3" "Hola"\n'
                'Player->AddTopic escultor\n'
                'if ( GetPCCell "Vivec" == 1 ) ; "comentario"\n'
                '"Gidar"->PositionCell 1 2 3 0 "Roca del Cuervo, Bar"\n'
                'ModPCFacRep 5 "Imperial Legion"')
        # A cell function's strings are cell values (cell_slots), no ids.
        self.assertEqual(drift.script_ids(text), [
            ('id', 'Falco'), ('path', 'vo\\a.mp3'), ('topic', 'escultor'),
            ('id', 'Gidar'), ('id', 'Imperial Legion')])

    def test_translated_id_in_a_script_is_flagged(self) -> None:
        mw = master('Morrowind.esm', [script('ModPCFacRep 5 "Imperial Legion"')])
        found = run_records([mw], [script('ModPCFacRep 5 "Imperial Legión"')])
        self.assertEqual(fields(found), [('Script', 's', '.text(ids)')])
        self.assertIn('Imperial Legión', found[0].ours)

    def test_id_case_and_path_slashes_are_ignored(self) -> None:
        mw = master('Morrowind.esm', [script('Say "Vo\\A.mp3" "Hi"\nPCJoinFaction "Imperial Legion"')])
        ours = script('Say "vo/a.mp3" "Hola"\nPCJoinFaction "imperial legion"')
        self.assertEqual(run_records([mw], [ours]), [])

    def test_a_mapped_cell_or_topic_rename_passes_and_no_other(self) -> None:
        mw = master('Morrowind.esm', [script('PositionCell 1 2 3 0 "Raven Rock, Bar"\nAddTopic "sculptor"')])
        ours = script('PositionCell 1 2 3 0 "Roca del Cuervo, Bar"\nAddTopic "Escultor"')
        self.assertEqual(drift.check_records([mw], [plugin([ours])], self.RENAMES), [])
        self.assertEqual(fields(run_records([mw], [ours])),
                         [('Script', 's', '.text(ids)'), ('Script', 's', '.text(cells)')])
        # a cell name in a non-cell slot is an id: no cell rename excuses it
        mw2 = master('Morrowind.esm', [script('ModPCFacRep 5 "Raven Rock, Bar"')])
        ours2 = script('ModPCFacRep 5 "Roca del Cuervo, Bar"')
        self.assertEqual(len(drift.check_records([mw2], [plugin([ours2])], self.RENAMES)), 1)

    def test_a_translated_id_in_a_result_script_is_flagged(self) -> None:
        en = [topic('t'), info('1', script_text='Journal BM_MoonSugar 30\nModPCFacRep 5 "Imperial Legion"')]
        es = [topic('t'), info('1', script_text='Journal BM_MoonSugar 30\nModPCFacRep 5 "Imperial Legión"')]
        self.assertEqual(fields(run_dialogue(en, es)), [('DialogueInfo', '1', '.script_text(ids)')])

    def test_a_bare_addtopic_pairs_with_its_quoted_rename(self) -> None:
        en = [topic('t'), info('1', script_text='AddTopic sculptor')]
        es = [topic('t'), info('1', script_text='AddTopic "escultor"')]
        self.assertEqual(run_dialogue(en, es, {'escultor': {'sculptor'}}), [])
        self.assertEqual(fields(run_dialogue(en, es)), [('DialogueInfo', '1', '.script_text(ids)')])

class RootRenamesNoCellTests(unittest.TestCase):
    """plan/261112-2155/I1: the root layer's check takes no cell renames
    (DEC-0634), so a Spanish cell value, cell, Region or cell setting is
    drift, and a clone beside a DELETED cell fails."""

    def test_a_spanish_cell_value_or_name_is_drift(self) -> None:
        en = [topic('t'), info('1', speaker_cell='Balmora, Guild of Mages'),
              {'type': 'Region', 'id': 'ai', 'name': 'Ascadian Isles Region'},
              gmst('sDefaultCellname', 'Wilderness'), interior('Eggmine', [])]
        es = [topic('t'), info('1', speaker_cell='Balmora, Gremio de Magos'),
              {'type': 'Region', 'id': 'ai', 'name': 'Región de las Islas Ascadian'},
              gmst('sDefaultCellname', 'Tierra salvaje'),
              interior('Eggmine', [], deleted=True), interior('Mina', [])]
        tally: collections.Counter[str] = collections.Counter()
        found = drift.check([master('Morrowind.esm', en)], [plugin(es)], {}, {}, tally)
        self.assertEqual(sorted(fields(found)), [
            ('Cell', 'int:eggmine', '<deleted>'), ('Cell', 'int:mina', '<record>'),
            ('DialogueInfo', '1', '.speaker_cell'),
            ('GameSetting', 'sdefaultcellname', '.value.data'), ('Region', 'ai', '.name')])
        self.assertNotIn('cell-value', tally)
        self.assertNotIn('cell-rename', tally)


class CellValueTests(unittest.TestCase):
    """Every cell value equals the master's in the same slot, or until
    research/2 roadmap C2 is a mod layer's rename, counted
    (plan/261112-2029 D1, D5)."""

    def assert_kinds(self, run: Any, field: str) -> None:
        """`run(cells, tally)` with a renamed value passes and counts one
        `cell-value`; with no pairs, or with a wrong value, it is drift."""
        tally: collections.Counter[str] = collections.Counter()
        self.assertEqual(run('renamed', CELLS, tally), [])
        self.assertEqual(tally, {'cell-value': 1})
        self.assertIn(field, [f.field for f in run('renamed', drift.NO_CELLS, None)])
        self.assertIn(field, [f.field for f in run('wrong', CELLS, None)])

    def test_a_record_cell_value_is_compared(self) -> None:
        values = {'renamed': 'Ebonheart, Cámaras del Gran Consejo', 'wrong': 'Mournhold'}
        trip = {'translation': [0.0, 0.0, 0.0], 'rotation': [0.0, 0.0, 0.0],
                'cell': 'Ebonheart, Grand Council Chambers'}
        mw = master('Morrowind.esm', [npc(travel_destinations=[trip], ai_packages=[dict(trip)])])
        for listname in ('travel_destinations', 'ai_packages'):
            with self.subTest(listname):
                def run(kind: str, cells: drift.CellPairs, tally: Any) -> list[drift.Finding]:
                    ours = npc(travel_destinations=[trip], ai_packages=[dict(trip)])
                    ours[listname] = [dict(trip, cell=values[kind])]
                    return run_records([mw], [ours], cells, tally)
                self.assert_kinds(run, f'.{listname}[].cell')

    def test_a_script_cell_argument_is_compared_quoted_or_bare(self) -> None:
        cases = {  # master text, ours with {} for the value, the rename
            'quoted': ('PositionCell 1 2 3 0 "Raven Rock, Bar"', 'PositionCell 1 2 3 0 "{}"',
                       'Roca del Cuervo, Bar'),
            'bare': ('PlaceItemCell "gold_001" Ghostgate 1 2 3 0',
                     'PlaceItemCell "gold_001" "{}" 1 2 3 0', 'Puerta Espiritual'),
            # ColonySeler: the cell first, where the engine reads none
            'misplaced': ('PositionCell "Raven Rock, Bar" 4480 3968 15820 0',
                          'PositionCell "{}" 4480 3968 15820 0', 'Roca del Cuervo, Bar')}
        for name, (text, ours, spanish) in cases.items():
            with self.subTest(name):
                mw = master('Morrowind.esm', [script(text)])

                def run(kind: str, cells: drift.CellPairs, tally: Any) -> list[drift.Finding]:
                    value = spanish if kind == 'renamed' else 'Vivec'
                    return run_records([mw], [script(ours.format(value))], cells, tally)
                self.assert_kinds(run, '.text(cells)')

    def test_a_bare_value_quoted_is_one_cell_value_and_no_logic(self) -> None:
        en = [topic('t'), info('1', script_text='ShowMap Ghostgate')]
        es = [topic('t'), info('1', script_text='ShowMap "Puerta Espiritual"')]
        tally: collections.Counter[str] = collections.Counter()
        self.assertEqual(run_dialogue(en, es, cells=CELLS, tally=tally), [])
        self.assertEqual(tally, {'cell-value': 1})
        bare = [topic('t'), info('1', script_text='GetPCCell Balmora\nPositionCell 1 2 3 0 Vivec')]
        quoted = [topic('t'), info('1', script_text='GetPCCell "Balmora"\nPositionCell 1 2 3 0 "Vivec"')]
        self.assertEqual(run_dialogue(bare, quoted), [])

    def test_a_prefix_value_passes_when_it_renames_a_cell_the_master_starts(self) -> None:
        # The engine reads bare `ShowMap Dren Plantation` as "Dren".
        en = [topic('t'), info('1', script_text='ShowMap Dren Plantation', speaker_cell='Balmora, Guild')]
        es = [topic('t'), info('1', script_text='ShowMap "Plantación Dren"',
                               speaker_cell='Balmora, Gremio de Magos')]
        tally: collections.Counter[str] = collections.Counter()
        self.assertEqual(run_dialogue(en, es, cells=CELLS, tally=tally), [])
        self.assertEqual(tally, {'cell-value': 2})
        # an exact slot needs the whole name
        mw = master('Morrowind.esm', [script('PositionCell 1 2 3 0 "Raven Rock"')])
        self.assertEqual(fields(run_records([mw], [script('PositionCell 1 2 3 0 "Roca del Cuervo, Bar"')],
                                            CELLS)), [('Script', 's', '.text(cells)')])

    def test_an_info_cell_value_is_compared(self) -> None:
        notcell = {'index': 0, 'filter_type': 'NotCell', 'function': 'NotCell', 'comparison': 'Equal',
                   'id': 'Balmora, Guild of Mages', 'value': {'type': 'Integer', 'data': 0}}
        values = {'renamed': 'Balmora, Gremio de Magos', 'wrong': 'Vivec'}
        en_speaker = [topic('t'), info('1', speaker_cell='Balmora, Guild of Mages')]
        en_filter = [topic('t'), info('1', filters=[notcell])]
        en_script = [topic('t'), info('1', script_text='AiFollowCell "x" "Balmora, Guild of Mages" 0 0 0 0')]
        cases = {
            '.speaker_cell': (en_speaker, lambda v: info('1', speaker_cell=v)),
            '.filters(cells)': (en_filter, lambda v: info('1', filters=[dict(notcell, id=v)])),
            '.script_text(cells)': (en_script, lambda v: info(
                '1', script_text=f'AiFollowCell "x" "{v}" 0 0 0 0'))}
        for field, (en, make) in cases.items():
            with self.subTest(field):
                def run(kind: str, cells: drift.CellPairs, tally: Any) -> list[drift.Finding]:
                    return run_dialogue(en, [topic('t'), make(values[kind])], cells=cells, tally=tally)
                self.assert_kinds(run, field)

    def test_a_value_added_or_reshaped_is_drift(self) -> None:
        notcell = {'index': 0, 'filter_type': 'NotCell', 'function': 'NotCell', 'comparison': 'Equal',
                   'id': 'Balmora, Guild of Mages', 'value': {'type': 'Integer', 'data': 0}}
        renamed = dict(notcell, id='Balmora, Gremio de Magos')
        cases = {
            # every name starts with "", so only the empty-master rule fails it
            'speaker cell added': ([info('1')], info('1', speaker_cell='Balmora, Gremio de Magos'),
                                   '.speaker_cell'),
            'NotCell turned Cell': ([info('1', filters=[notcell])],
                                    info('1', filters=[dict(renamed, filter_type='Cell', function='Cell')]),
                                    '.filters'),
            'filter added': ([info('1')], info('1', filters=[renamed]), '.filters(cells)'),
            'filter dropped': ([info('1', filters=[notcell])], info('1'), '.filters(cells)'),
            'argument added': ([info('1', script_text='GetPCCell "Ghostgate"')],
                               info('1', script_text='GetPCCell "Puerta Espiritual"\n'
                                                     'GetPCCell "Puerta Espiritual"'),
                               '.script_text(cells)')}
        for name, (en, es, field) in cases.items():
            with self.subTest(name):
                found = run_dialogue([topic('t')] + en, [topic('t'), es], cells=CELLS)
                self.assertIn(field, [f.field for f in found])

    def test_copies_and_twins_are_compared_with_their_originals_master(self) -> None:
        pc = DialogueTests.pc
        data = info('1')['data']
        en = [topic('t'), info('1', speaker_cell='Balmora, Guild of Mages')]
        for value, findings, counted in (('Balmora, Gremio de Magos', [], 3), ('Vivec', ['1', '1F', '2f'], 0)):
            with self.subTest(value):
                male = dict(data, speaker_sex='Male')
                es = [topic('t'),
                      info('1', filters=[pc(0)], next_id='1F', speaker_cell=value, data=male),
                      info('1F', '1', filters=[pc(1)], text='Hola, forastera.', speaker_cell=value,
                           data=male),
                      info('2f', '1F', filters=[pc(0)], speaker_cell=value,
                           data=dict(data, speaker_sex='Female'), text='Hola, señora.')]
                tally: collections.Counter[str] = collections.Counter()
                found = run_dialogue(en, es, cells=CELLS, tally=tally)
                self.assertEqual(sorted(f.id for f in found if f.field == '.speaker_cell'), findings)
                self.assertEqual(tally['cell-value'], counted)
                self.assertEqual((tally['player-sex'], tally['speaker-sex']), (1, 1))

    def test_the_partner_choice_ignores_cell_values(self) -> None:
        # Two master lines share an id and differ only in their speaker cell:
        # the cell-blind choice takes the first, so a value the second holds
        # is drift against the first, never a reason to switch.
        en = [topic('a'), info('1', speaker_cell='Balmora'), topic('b'), info('1', speaker_cell='Vivec')]
        found = run_dialogue(en, [topic('a'), info('1', speaker_cell='Vivec')])
        self.assertEqual([(f.field, f.master) for f in found], [('.speaker_cell', '"Balmora"')])

    def test_a_door_destination_is_compared(self) -> None:
        def door(cell: str, mast: int = 0) -> Record:
            return ref(5, 'door', (1, 1, 1), mast,
                       destination={'cell': cell, 'translation': [0, 0, 0], 'rotation': [0, 0, 0]})
        mw = master('Morrowind.esm', [interior('Hall', [door('Balmora, Guild of Mages')])])
        values = {'renamed': 'Balmora, Gremio de Magos', 'wrong': 'Vivec'}

        def run(kind: str, cells: drift.CellPairs, tally: Any) -> list[drift.Finding]:
            es = plugin([interior('Hall', [door(values[kind], 1)])])
            return drift.check_cells([mw], [es], {}, tally, None, cells)
        self.assert_kinds(run, 'Morrowind.esm#5 door.destination.cell')

    def test_cell_slots_read_each_argument_as_the_engine_does(self) -> None:
        text = ('if ( GetPCCell "Vivec, Arena" == 1 ) ; "comentario"\n'
                'ShowMap Dren Plantation\n'
                '"Gidar"->PositionCell 1, 2, 3, 0, Vivec\n'
                'PositionCell 1 2 3 0 "Raven Rock, Bar" AiFollowCell "x" "Vos" 0 0 0 0\n'
                'PlaceItemCell "gold_001" 7 1 2 3')
        self.assertEqual(drift.cell_slots(text), [
            ('Vivec, Arena', False), ('Dren', False), ('Vivec', True), ('Raven Rock, Bar', True),
            ('x', True), ('Vos', True), ('gold_001', True)])
        self.assertEqual(drift.logic(text)[2], '"s"->positioncell 1 2 3 0 "s"')

    def test_an_empty_master_value_renames_nothing(self) -> None:
        self.assertFalse(CELLS.renamed('', 'Balmora, Gremio de Magos', False))
        self.assertTrue(CELLS.renamed('balmora', 'Balmora, Gremio de Magos', False))
        self.assertFalse(CELLS.renamed('balmora', 'Balmora, Gremio de Magos', True))


def exterior(name: str, grid: list[int], **over: Any) -> Record:
    rec: Record = {'type': 'Cell', 'flags': '', 'name': name, 'data': {'flags': '', 'grid': grid},
                   'references': []}
    rec.update(over)
    return rec


def path_grid(cell: str, grid: list[int]) -> Record:
    return {'type': 'PathGrid', 'cell': cell, 'data': {'grid': grid, 'granularity': 1024,
                                                     'point_count': 1},
            'points': [{'location': [0, 0, 0]}]}


class CellNameTests(unittest.TestCase):
    """A cell's, path grid's, Region's and cell setting's name equals the
    master's, or is a rename the caller's pairs hold, counted as
    `cell-rename`; a cell or interior grid no master defines and a DELETED
    cell fail unless a rename makes them (plan/261112-2029 D1, D4). The
    root layer passes no pairs since C1 (RootRenamesNoCellTests)."""

    PAIRS = drift.CellPairs(lambda: [('Eggmine', 'Mina'), ('Wolverine Hall', 'Pabellón del Carcayú'),
                                     ('Cavern of the Incarnate', 'Caverna del Encarnado'),
                                     ('Wilderness', 'Tierra salvaje'),
                                     ('Ascadian Isles Region', 'Región de las Islas Ascadias')])

    def cells(self, en: list[Record], es: list[Record], pairs: drift.CellPairs,
              tally: 'collections.Counter[str] | None' = None) -> list[tuple[str, str, str]]:
        return fields(drift.check_cells([master('Morrowind.esm', en)], [plugin(es)], {}, tally,
                                        None, pairs))

    def test_a_renamed_interior_passes_and_counts(self) -> None:
        en = [interior('Eggmine', []), path_grid('Eggmine', [0, 0])]
        es = [interior('Eggmine', [], deleted=True), interior('Mina', []), path_grid('Mina', [0, 0])]
        tally: collections.Counter[str] = collections.Counter()
        self.assertEqual(self.cells(en, es, self.PAIRS, tally), [])
        self.assertEqual(tally, {'cell-rename': 3})
        self.assertEqual(self.cells(en, es, drift.NO_CELLS), [
            ('Cell', 'int:eggmine', '<deleted>'), ('Cell', 'int:mina', '<record>'),
            ('PathGrid', 'int:mina', '<record>')])

    def test_an_interior_or_grid_no_master_defines_is_drift(self) -> None:
        en = [interior('Eggmine', [])]
        es = [interior('Mina Nueva', []), path_grid('Mina Nueva', [0, 0]),
              interior('Hall', [], deleted=True)]
        self.assertEqual(self.cells(en, es, self.PAIRS), [
            ('Cell', 'int:hall', '<deleted>'), ('Cell', 'int:mina nueva', '<record>'),
            ('PathGrid', 'int:mina nueva', '<record>')])

    def test_an_exterior_name_and_grid_cell_are_compared(self) -> None:
        en = [exterior('Wolverine Hall', [18, 3]), path_grid('Wolverine Hall', [18, 3])]
        for name, value, want in (('renamed', 'Pabellón del Carcayú', []),
                                  ('wrong', 'Sadrith Mora', [('Cell', 'ext:18,3', '.name'),
                                                             ('PathGrid', 'ext:18,3', '.cell')])):
            with self.subTest(name):
                tally: collections.Counter[str] = collections.Counter()
                es = [exterior(value, [18, 3]), path_grid(value, [18, 3])]
                self.assertEqual(self.cells(en, es, self.PAIRS, tally), want)
                self.assertEqual(tally['cell-rename'], 0 if want else 2)

    def test_a_grid_at_0_0_naming_no_interior_is_an_exteriors(self) -> None:
        # OpenMW's rule: (0,0) is an interior's grid only when its cell
        # names an interior; a region name there keys the exterior.
        en = [exterior('', [0, 0], region='Ascadian Isles Region'),
              path_grid('Ascadian Isles Region', [0, 0])]
        es = [path_grid('Región de las Islas Ascadias', [0, 0])]
        self.assertEqual(self.cells(en, es, self.PAIRS), [])
        self.assertEqual(self.cells(en, es, drift.NO_CELLS), [('PathGrid', 'ext:0,0', '.cell')])

    def test_a_region_and_a_cell_setting_take_injected_pairs(self) -> None:
        region = {'type': 'Region', 'id': 'AI', 'name': 'Ascadian Isles Region'}
        en = [region, gmst('sDefaultCellname', 'Wilderness'),
              gmst('sStartCell', 'Cavern of the Incarnate'), gmst('sStartCellError', 'No cell.')]
        good = [dict(region, name='Región de las Islas Ascadias'),
                gmst('sDefaultCellname', 'Tierra salvaje'),
                gmst('sStartCell', 'Caverna del Encarnado'), gmst('sStartCellError', 'Sin celda.')]
        tally: collections.Counter[str] = collections.Counter()
        self.assertEqual(run_records([master('Morrowind.esm', en)], good, self.PAIRS, tally), [])
        self.assertEqual(tally, {'cell-rename': 3})
        bad = [dict(region, name='Islas'), gmst('sDefaultCellname', 'Campo'),
               gmst('sStartCell', 'Cueva')]
        self.assertEqual(fields(run_records([master('Morrowind.esm', en)], bad, self.PAIRS)), [
            ('Region', 'ai', '.name'), ('GameSetting', 'sdefaultcellname', '.value.data'),
            ('GameSetting', 'sstartcell', '.value.data')])


class OrderTests(unittest.TestCase):
    def test_infos_take_the_engines_order(self) -> None:
        def at(iid: str, prev: str = '', deleted: bool = False, tag: str = '') -> Record:
            return {'id': iid, 'prev_id': prev, 'tag': tag,
                    **({'deleted': True} if deleted else {})}
        order = drift.Order()
        order.insert(at('b'))                   # first
        order.insert(at('a'))                   # no prev_id: goes first
        order.insert(at('c', 'b'))              # after its prev
        order.insert(at('d', 'gone'))           # unknown prev: last
        self.assertEqual([i['id'] for i in order.final()], ['a', 'b', 'c', 'd'])
        order.insert(at('c', 'b', tag='new'))   # same prev: replaced in place
        order.insert(at('a', 'd'))              # new prev: moved after it
        order.insert(at('b', deleted=True))     # deleted: kept for order, hidden
        self.assertEqual([(i['id'], i['tag']) for i in order.final()],
                         [('c', 'new'), ('d', ''), ('a', '')])
        order.insert(at('e', 'b'))              # a deleted info still anchors
        self.assertEqual([i['id'] for i in order.final()], ['e', 'c', 'd', 'a'])



class DeclaredTests(unittest.TestCase):
    """Each excuse the check makes is counted under a category that names
    its DEVIATIONS.md entries (DEVS)."""

    def test_records_count_expansion_values_and_bytecode(self) -> None:
        tally: collections.Counter[str] = collections.Counter()
        mw = master('Morrowind.esm', [npc(), script('set x to 1')])
        tr = master('Tribunal.esm', [npc(ai_data={'fight': 30})], ['Morrowind.esm'])
        ours = [npc(ai_data={'fight': 30}), script('set x to 1', bytecode='BBBB')]
        found = drift.check_records([mw, tr], [plugin(ours)], drift.NO_RENAMES, tally)
        self.assertEqual(found, [])
        self.assertEqual(tally, {'expansion': 1, 'bytecode': 1})
        tally.clear()
        named = Layer('Tribunal (es).esp', ['Morrowind.esm', 'Tribunal.esm'], ours[:1])
        drift.check_records([mw, tr], [named], drift.NO_RENAMES, tally)
        self.assertEqual(tally, {})

    def test_dialogue_counts_each_excuse(self) -> None:
        data = info('1')['data']
        pc = DialogueTests.pc
        journal = info('j10', data=dict(data, dialogue_type='Journal', disposition=10))
        en = [topic('Q', 'Journal'), journal, topic('t'),
              info('1', next_id='2', sound_path='vo\\a.mp3'), info('2', '1'),
              topic('old')]
        es = [topic('Q', 'Journal'), dict(journal, quest_state='Finished'), topic('t'),
              info('1', filters=[pc(0)], next_id='1F', sound_path='vo\\a.mp3'),
              info('1F', '1', filters=[pc(1)], text='Hola, @forastera#.', sound_path='vo\\a.mp3'),
              info('2', '1F', data=dict(data, speaker_sex='Male')),
              info('2f', '2', data=dict(data, speaker_sex='Female'), text='Hola, señora.'),
              dict(topic('old'), flags='DELETED')]
        tally: collections.Counter[str] = collections.Counter()
        found = drift.check_dialogue([master('Morrowind.esm', en)], [plugin(es)], {}, {}, drift.NO_CELLS, tally)
        self.assertEqual(found, [])
        self.assertEqual(tally, {'journal-flags': 1, 'player-sex': 1, 'voiced-twin': 1,
                                 'markers': 1, 'speaker-sex': 1, 'topic-rename': 1})

    def test_a_category_excuses_only_under_live_entries(self) -> None:
        tally = collections.Counter({'header': 3, 'topic-merge': 2, 'new-excuse': 1,
                                     'override DEV-CORE-99': 1})
        live = frozenset({'DEV-CORE-1', 'DEV-CORE-4', 'DEV-CORE-14', 'DEV-CORE-15'})
        self.assertEqual(drift.undeclared('CORE', tally, live), [
            'esm-reverts: new-excuse excuses 1 and names no DEV entry (DEVS)',
            'esm-reverts: override DEV-CORE-99 excuses 1 under DEV-CORE-99, no live entry',
            'esm-reverts: topic-merge excuses 2 under DEV-CORE-16, no live entry'])
        self.assertIn('esm-reverts: header excuses 3 under DEV-CORE-1, no live entry',
                      drift.undeclared('CORE', tally, frozenset({'DEV-CORE-14', 'DEV-CORE-15'})))
        self.assertIn('esm-reverts: the font line (DEV-CORE-15) is no live entry',
                      drift.undeclared('CORE', collections.Counter(), frozenset({'DEV-CORE-14'})))
        self.assertEqual(drift.survey('CORE', collections.Counter({'header': 1, 'keep DEV-CORE-3': 2})),
                         ['excused: header 1 (DEV-CORE-1)', 'excused: keep DEV-CORE-3 2 (DEV-CORE-3)',
                          'not read: the .top files (DEV-CORE-14)',
                          'not read: the .cel files (DEV-CORE-4)',
                          'not read: the font line (DEV-CORE-15)'])

    def test_a_mod_layer_falls_back_to_the_shared_entries(self) -> None:
        """Intent: a mod layer with no table of its own is excused for what
        every mod layer does, and for nothing else. Why it exists: the
        fallback must not excuse a translation layer or a new category.
        Scenario: a new layer NEW, Patch for Purists and core each count a
        header, a renamed cell and an unknown excuse."""
        tally = collections.Counter({'header': 1, 'cell-rename': 2, 'new-excuse': 1})
        live = frozenset({'DEV-CORE-4', 'DEV-CORE-18', 'DEV-CORE-19', 'DEV-CORE-20',
                          'DEV-PFP-4', 'DEV-PFP-6'})
        self.assertEqual(drift.undeclared('NEW', tally, live, mod=True),
                         ['esm-reverts: new-excuse excuses 1 and names no DEV entry (DEVS)'])
        # A vanilla line the mod restates takes core's split in every mod layer.
        self.assertEqual(drift.undeclared('NEW', collections.Counter({'sex-split': 2}), live,
                                          mod=True), [])
        self.assertEqual(drift.survey('NEW', tally, mod=True)[:2],
                         ['excused: cell-rename 2 (DEV-CORE-19)', 'excused: header 1 (DEV-CORE-18)'])
        # PfP's own table wins where it names a category, as for its header.
        self.assertEqual(drift.survey('PFP', tally, mod=True)[:2],
                         ['excused: cell-rename 2 (DEV-CORE-19)', 'excused: header 1 (DEV-PFP-4)'])
        self.assertEqual(len(drift.undeclared('NEW', tally, live)), 3)
        self.assertIn('esm-reverts: header excuses 1 under DEV-CORE-18, no live entry',
                      drift.undeclared('NEW', tally, frozenset(), mod=True))
        # Every mod layer's .cel is unread, under core's entry (TOOL-0635).
        self.assertEqual(drift.survey('NEW', tally, mod=True)[-1],
                         'not read: the .cel file (DEV-CORE-4)')
        self.assertIn('esm-reverts: the .cel file (DEV-CORE-4) is no live entry',
                      drift.undeclared('NEW', tally, frozenset(), mod=True))
        self.assertNotIn('not read: the .cel file (DEV-CORE-4)', drift.survey('NEW', tally))

    def test_a_category_naming_no_entry_fails(self) -> None:
        """Regression: an empty tuple once let `topic-merge` excuse its
        topics with no entry behind it."""
        tally = collections.Counter({'header': 1})
        with mock.patch.dict(drift.DEVS, {'CORE': {'header': ()}}):
            self.assertEqual(drift.undeclared('CORE', tally,
                                              frozenset({'DEV-CORE-4', 'DEV-CORE-14',
                                                         'DEV-CORE-15'})),
                             ['esm-reverts: header excuses 1 and names no DEV entry (DEVS)'])

    def test_every_declared_entry_is_live_and_the_layers_own(self) -> None:
        from tools.checks import deviations
        from tools.layout import tree
        live = deviations.live_ids(tree())
        root = str(tree().layer().deviations)
        for _what, dev in drift.MOD_NOT_READ:
            self.assertIn(dev, live)
        for tag, table in (*drift.DEVS.items(), (root, drift.MOD_DEVS)):
            for category, ids in table.items():
                with self.subTest(tag=tag, category=category):
                    self.assertTrue(ids)
                for dev in ids:
                    with self.subTest(tag=tag, category=category):
                        self.assertIn(dev, live)
                        self.assertTrue(dev.startswith(f'DEV-{tag}-'), dev)


if __name__ == '__main__':
    unittest.main()
