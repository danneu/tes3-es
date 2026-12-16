"""`just changed`: the visible texts the working tree changes against a ref."""

import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile
import unittest
from typing import Any
from unittest import mock

from fixture_layers import Declared, build, write

from tools import layout
from tools.edit import changed
from tools.repo import ROOT

HELLO = 'core/Morrowind (es)/31_Dialogue/0001_Hello.json'
OTHER = 'core/Morrowind (es)/31_Dialogue/0002_Hello.json'
STORE = 'pfp/Dialogue.json'
PLACES = [('core/Morrowind (es)', 'core/Morrowind (es)'),
          ('pfp', 'pfp')]


def info(iid: str, text: str, **more: Any) -> dict[str, Any]:
    return {'type': 'DialogueInfo', 'id': iid, 'text': text, **more}


def topic(name: str) -> dict[str, Any]:
    return {'type': 'Dialogue', 'id': name, 'dialogue_type': 'Topic'}


def shown(old: list[tuple[str, list[dict[str, Any]]]],
          new: list[tuple[str, list[dict[str, Any]]]]) -> list[list[str]]:
    return [c.lines() for c in changed.changes(changed.texts_of(old, PLACES),
                                                changed.texts_of(new, PLACES))]


class ChangesTest(unittest.TestCase):
    def test_a_reworded_line_shows_its_record_old_and_new_text(self) -> None:
        self.assertEqual(
            shown([(HELLO, [topic('Hello'), info('1', '¡Suéltalo, mujer!')])],
                  [(HELLO, [topic('Hello'), info('1', '¡Suéltalo ya!')])]),
            [['core/Morrowind (es) DialogueInfo Hello 1 text',
              '  - ¡Suéltalo, mujer!', '  + ¡Suéltalo ya!']])

    def test_a_record_moved_between_files_of_one_plugin_is_no_change(self) -> None:
        self.assertEqual(shown([(HELLO, [topic('Hello'), info('1', 'Hola.')]), (OTHER, [])],
                               [(HELLO, []), (OTHER, [topic('Hello'), info('1', 'Hola.')])]),
                         [])

    def test_an_id_reused_in_two_topics_is_two_lines(self) -> None:
        old = [(HELLO, [topic('a'), info('1', 'Uno.'), topic('b'), info('1', 'Dos.')])]
        new = [(HELLO, [topic('a'), info('1', 'Uno.'), topic('b'), info('1', 'Tres.')])]
        self.assertEqual([lines[0] for lines in shown(old, new)],
                         ['core/Morrowind (es) DialogueInfo b 1 text'])

    def test_script_and_store_literals_are_visible_text(self) -> None:
        script = 'Choice "Sí, aquí está." 1 "No." 2'
        old = [(HELLO, [topic('a'), info('1', 'x', script_text=script)]),
               (STORE, [topic('a'), {
                   'type': 'DialogueInfo', 'id': '2',
                   'literals': {'script_text': {'No, not yet.': 'No, aún no.'}}}])]
        new = [(HELLO, [topic('a'), info('1', 'x', script_text=script.replace('No.', 'Nunca.'))]),
               (STORE, [topic('a'), {
                   'type': 'DialogueInfo', 'id': '2',
                   'literals': {'script_text': {'No, not yet.': 'Todavía no.'}}}])]
        self.assertEqual(shown(old, new), [
            ['core/Morrowind (es) DialogueInfo a 1 script_text literals',
             '  - Sí, aquí está. | No.', '  + Sí, aquí está. | Nunca.'],
            ['pfp DialogueInfo a 2 script_text "No, not yet."',
             '  - No, aún no.', '  + Todavía no.']])

    def test_a_new_and_a_deleted_text_show_one_side(self) -> None:
        self.assertEqual(
            shown([(HELLO, [topic('a'), info('1', 'Viejo.')])],
                  [(HELLO, [topic('a'), info('1', 'Viejo.', flags='DELETED'),
                            info('2', 'Nuevo.')])]),
            [['core/Morrowind (es) DialogueInfo a 1 text', '  - Viejo.'],
             ['core/Morrowind (es) DialogueInfo a 2 text', '  + Nuevo.']])

    def test_a_cell_records_name_is_no_visible_text(self) -> None:
        # The shown name lives in the cell-names table (plan/261112-1915/D8).
        cell = {'type': 'Cell', 'name': 'Balmora, Club del Consejo'}
        self.assertEqual(shown([(HELLO, [cell])],
                               [(HELLO, [dict(cell, name='Balmora, Club Consistorial')])]), [])

    def test_a_cell_rename_is_one_change_of_its_table_row(self) -> None:
        old = {('Cell', 'Balmora, Council Club'): 'Balmora, Club del Consejo',
               ('Cell', 'Gone'): 'Ido'}
        new = {('Cell', 'Balmora, Council Club'): 'Balmora, Club Consistorial',
               ('Cell', 'New'): 'Nuevo'}
        self.assertEqual([c.lines() for c in changed.row_changes('core/cell-names', old, new)], [
            ['core/cell-names Cell Balmora, Council Club name',
             '  - Balmora, Club del Consejo', '  + Balmora, Club Consistorial'],
            ['core/cell-names Cell Gone name', '  - Ido'],
            ['core/cell-names Cell New name', '  + Nuevo']])

    def test_a_long_text_shows_only_the_words_around_its_change(self) -> None:
        words = [f'palabra{n}' for n in range(80)]
        old, new = ' '.join(words), ' '.join(words[:40] + ['cambio'] + words[41:])
        before, after = changed.shorten(old, new)
        self.assertEqual(before, '... ' + ' '.join(words[34:47]) + ' ...')
        self.assertEqual(after, '... ' + ' '.join(words[34:40] + ['cambio'] + words[41:47])
                         + ' ...')


class GitTest(unittest.TestCase):
    """The paths and old contents come from git: staged, unstaged, untracked, deleted."""

    def git(self, *args: str) -> None:
        env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
        subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', *args],
                       cwd=self.root, env=env, check=True, capture_output=True)

    def write(self, path: str, records: list[dict[str, Any]]) -> None:
        (self.root / path).parent.mkdir(parents=True, exist_ok=True)
        (self.root / path).write_text(json.dumps(records, ensure_ascii=False), encoding='utf-8')

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.git('init', '-q')
        self.write(HELLO, [topic('a'), info('1', 'Hola.')])
        self.write(OTHER, [topic('b'), info('2', 'Adiós.')])
        self.write('core/tables/x.json', [])
        self.git('add', '.')
        self.git('commit', '-q', '-m', 'base')

    def test_every_kind_of_change_is_read_and_its_old_content_found(self) -> None:
        self.write(HELLO, [topic('a'), info('1', 'Buenas.')])
        (self.root / OTHER).unlink()
        self.write(STORE, [topic('a'), info('3', 'Nuevo.')])
        self.write('core/tables/x.json', [{'type': 'Npc'}])
        paths = changed.changed_paths(self.root, 'HEAD', PLACES)
        self.assertEqual(paths, [HELLO, OTHER, STORE])
        old = changed.at_ref(self.root, 'HEAD', paths)
        self.assertEqual(sorted(old), [HELLO, OTHER])
        self.assertEqual(json.loads(old[OTHER]), [topic('b'), info('2', 'Adiós.')])

    def test_a_table_row_edit_is_read_against_the_ref(self) -> None:
        tree = build(self.root, Declared('core', masters=['M']))
        table = tree.place('core', 'cell-names')
        write(table, 'A\tA uno\nB\tBe\n')
        self.git('add', '.')
        self.git('commit', '-q', '-m', 'table')
        write(table, 'A\tA dos\nB\tBe\n')
        found = changed.table_changes(self.root, 'HEAD', tree)
        self.assertEqual([c.lines() for c in found],
                         [['core/cell-names Cell A name', '  - A uno', '  + A dos']])

    def test_a_mod_layer_name_edit_is_listed_by_layer_kind_and_name(self) -> None:
        # A mod layer's object names live in its names table, not its store.
        tree = build(self.root, Declared('core', masters=['M']),
                     Declared('tamriel-rebuilt', parent='core', mod='TR_Mainland.esm'))
        table = tree.place('tamriel-rebuilt', 'names')
        head = '# type\tenglish\tspanish\tnote\n'
        write(table, head + 'Book\tSupport Pillar\tPilar de soporte\t\n')
        self.git('add', '.')
        self.git('commit', '-q', '-m', 'names')
        write(table, head + 'Book\tSupport Pillar\tPuntal\t\nWeapon\tAxe\tHacha\t\n')
        found = changed.table_changes(self.root, 'HEAD', tree)
        self.assertEqual([c.lines() for c in found], [
            ['tamriel-rebuilt/names Book Support Pillar name',
             '  - Pilar de soporte', '  + Puntal'],
            ['tamriel-rebuilt/names Weapon Axe name', '  + Hacha']])

    def commit_then_edit(self, tree: Any, part: str, before: str, after: str,
                         layer: str = 'core') -> list[list[str]]:
        table = tree.place(layer, part)
        write(table, before)
        self.git('add', '.')
        self.git('commit', '-q', '-m', part)
        write(table, after)
        return [c.lines() for c in changed.table_changes(self.root, 'HEAD', tree)]

    def test_an_l10n_value_edit_is_listed_by_file_and_key(self) -> None:
        tree = build(self.root, Declared('core', masters=['M']))
        catalog = tree.place('core', 'l10n') / 'Interface' / 'es.yaml'
        write(catalog, 'Yes: "Sí"\nNo: "No"\n')
        self.git('add', '.')
        self.git('commit', '-q', '-m', 'l10n')
        write(catalog, 'Yes: "Vale"\nNo: "No"\nCancel: "Cancelar"\n')
        found = changed.table_changes(self.root, 'HEAD', tree)
        self.assertEqual([c.lines() for c in found], [
            ['core/l10n Interface/es.yaml Cancel', '  + Cancelar'],
            ['core/l10n Interface/es.yaml Yes', '  - Sí', '  + Vale']])

    def test_a_staged_move_lists_both_files(self) -> None:
        # git pairs a staged move into one rename naming only its new path.
        tree = build(self.root, Declared('core', masters=['M']))
        catalog = tree.place('core', 'l10n') / 'Interface' / 'es.yaml'
        write(catalog, 'Yes: "Sí"\nNo: "No"\nOk: "Vale"\n')
        self.git('add', '.')
        self.git('commit', '-q', '-m', 'l10n')
        moved = tree.place('core', 'l10n') / 'Menu' / 'es.yaml'
        moved.parent.mkdir(parents=True)
        self.git('mv', str(catalog), str(moved))
        found = changed.table_changes(self.root, 'HEAD', tree)
        self.assertEqual([c.lines()[0] for c in found], [
            'core/l10n Interface/es.yaml No', 'core/l10n Interface/es.yaml Ok',
            'core/l10n Interface/es.yaml Yes', 'core/l10n Menu/es.yaml No',
            'core/l10n Menu/es.yaml Ok', 'core/l10n Menu/es.yaml Yes'])

    def test_a_table_row_edit_shows_the_row_and_skips_comments(self) -> None:
        tree = build(self.root, Declared('core', masters=['M']))
        self.assertEqual(
            self.commit_then_edit(tree, 'phrase-forms',
                                  '# head\nforastera\tforastero\tnote\n',
                                  '# new head\n\nforastera\tforastero\tnota\nb\tc\td\n'),
            [['core/phrase-forms line 3', '  - forastera\tforastero\tnote',
              '  + forastera\tforastero\tnota'],
             ['core/phrase-forms line 4', '  + b\tc\td']])

    def test_a_script_line_edit_shows_its_file_and_line(self) -> None:
        tree = build(self.root, Declared('core', masters=['M']))
        script = tree.place('core', 'scripts') / 'tes3es' / 'guard.lua'
        write(script, '-- a\nlocal m = "Hola"\nreturn m\n')
        self.git('add', '.')
        self.git('commit', '-q', '-m', 'script')
        write(script, '-- a\nreturn m\n')
        self.assertEqual([c.lines() for c in changed.table_changes(self.root, 'HEAD', tree)],
                         [['core/scripts tes3es/guard.lua line 2', '  - local m = "Hola"']])

    def test_a_catalog_that_is_no_mapping_stops_the_run(self) -> None:
        with self.assertRaisesRegex(changed.Unreadable, 'not a mapping'):
            changed.yaml_values(b'- a\n- b\n', 'x/es.yaml')
        with self.assertRaisesRegex(changed.Unreadable, 'not UTF-8'):
            changed.numbered(bytes([255]), 'x.tsv', rows=True)

    def test_a_names_table_it_cannot_read_stops_the_run(self) -> None:
        tree = build(self.root, Declared('core', masters=['M']),
                     Declared('tamriel-rebuilt', parent='core', mod='TR_Mainland.esm'))
        write(tree.place('tamriel-rebuilt', 'names'), 'Book\tA\tB\t\n')
        with self.assertRaisesRegex(changed.Unreadable, 'names.tsv'):
            changed.table_changes(self.root, 'HEAD', tree)

    def test_a_cell_table_the_build_would_refuse_stops_the_run(self) -> None:
        with self.assertRaisesRegex(changed.Unreadable, 'not UTF-8'):
            changed.cell_rows(bytes([255]), 'core/tables/cell-names.tsv', 'core')
        with self.assertRaisesRegex(changed.Unreadable, 'empty field'):
            changed.cell_rows(b'A\t\n', 'core/tables/cell-names.tsv', 'core')

    def test_a_file_it_cannot_open_stops_the_run(self) -> None:
        (self.root / 'dir.json').mkdir()
        with mock.patch.object(Path, 'is_file', return_value=True), \
                self.assertRaisesRegex(changed.Unreadable, 'dir.json'):
            changed.current(self.root, 'dir.json')
        self.assertIsNone(changed.current(self.root, 'absent.json'))

    def test_a_store_file_that_is_no_list_of_records_stops_the_run(self) -> None:
        with self.assertRaisesRegex(changed.Unreadable, 'not a list of records'):
            changed.records(b'{"type": "Book"}', STORE)
        with self.assertRaisesRegex(changed.Unreadable, STORE):
            changed.records(b'[{"type": ', STORE)


class PartsTest(unittest.TestCase):
    """Every part of tools/layout.py#PARTS says whether the player sees its
    text, and each shown part has a reader here, so none is missed."""

    def test_every_part_says_whether_the_player_sees_it(self) -> None:
        for name, part in layout.PARTS.items():
            with self.subTest(part=name):
                self.assertIsInstance(part.shown, (layout.Shown, layout.Unlisted))
                if isinstance(part.shown, layout.Unlisted):
                    self.assertTrue(part.shown.why.strip(), 'an unlisted part says why')
        self.assertEqual(changed.unread(), [])

    def test_a_part_with_no_declaration_is_refused(self) -> None:
        with self.assertRaises(TypeError):
            layout.Part('tables/new.tsv')  # type: ignore[call-arg]

    def test_a_shown_part_in_a_form_with_no_reader_stops_the_run(self) -> None:
        parts = dict(layout.PARTS, new=layout.Part('tables/new.tsv',
                                                   shown=layout.Shown('pictures')))
        with mock.patch.object(changed, 'PARTS', parts), \
                mock.patch('sys.stderr') as err:
            self.assertEqual(changed.main([]), 2)
        self.assertIn('new', ''.join(str(c.args[0]) for c in err.write.call_args_list))

    def test_no_shown_part_lies_inside_another(self) -> None:
        # One file read by two readers would list its changes twice.
        places = {name: part.path for name, part in layout.PARTS.items()
                  if isinstance(part.shown, layout.Shown)}
        for name, path in places.items():
            for other, inner in places.items():
                if other != name:
                    self.assertFalse(inner.startswith(path + '/'), f'{other} is in {name}')


@unittest.skipUnless(shutil.which('just'), 'just runs the precommit recipe')
class PrecommitRecipeTest(unittest.TestCase):
    """The real `precommit` recipe, with a stand-in `just check-quick` on
    PATH and stand-ins for `tools.edit.changed` and `tools.checks.sets`."""

    def run_recipe(self, checks: int, listed: int, heads: str = '',
                   head_checks: int = 0) -> subprocess.CompletedProcess[str]:
        just = shutil.which('just')
        assert just is not None
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            shutil.copy(ROOT / 'justfile', root / 'justfile')
            (root / 'tools' / 'edit').mkdir(parents=True)
            (root / 'tools' / 'checks').mkdir()
            (root / 'tools' / 'checks' / '__init__.py').write_text('')
            (root / 'tools' / 'checks' / 'sets.py').write_text(f'print({heads!r})\n')
            shutil.copy(ROOT / 'tools/commands.just', root / 'tools')
            (root / 'tools' / '__init__.py').write_text('')
            (root / 'tools' / 'edit' / '__init__.py').write_text('')
            (root / 'tools' / 'edit' / 'changed.py').write_text(
                f"import sys\nprint('changed: ' + ' '.join(sys.argv[1:]))\nsys.exit({listed})\n")
            bin_folder = root / 'bin'
            bin_folder.mkdir()
            stub = bin_folder / 'just'
            stub.write_text(f'#!/bin/sh\necho "stub just $*"\n'
                            f'[ -n "$2" ] && exit {head_checks}\nexit {checks}\n')
            stub.chmod(stub.stat().st_mode | stat.S_IXUSR)
            env = {**os.environ, 'PATH': f"{bin_folder}{os.pathsep}{os.environ['PATH']}"}
            return subprocess.run([just, '--justfile', str(root / 'justfile'), 'precommit'],
                                  cwd=root, env=env, capture_output=True, text=True)

    def test_a_failed_check_still_prints_the_list_and_fails_the_recipe(self) -> None:
        # A <!-- history-note -->TOOL-XXXX<!-- /history-note --> placeholder
        # fails `cites` on purpose; the committer still needs the list
        # (TOOL-0549).
        result = self.run_recipe(checks=3, listed=0)
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertIn('stub just check-quick', result.stdout)
        self.assertIn('changed: HEAD', result.stdout)
        self.assertIn('check-quick failed', result.stderr)

    def test_a_list_it_cannot_read_fails_the_recipe_after_passing_checks(self) -> None:
        result = self.run_recipe(checks=0, listed=2)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn('changed: HEAD', result.stdout)
        self.assertNotIn('confirm each record', result.stdout)
        self.assertIn('no list of changed records', result.stderr)

    def test_with_no_list_the_check_status_stands_and_nothing_is_confirmed(self) -> None:
        result = self.run_recipe(checks=1, listed=2)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertNotIn('confirm each record', result.stdout)
        self.assertIn('no list of changed records', result.stderr)

    def test_passing_checks_and_list_pass(self) -> None:
        result = self.run_recipe(checks=0, listed=0)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('confirm each record', result.stdout)
        self.assertNotIn('stub just check-quick td', result.stdout)

    def test_each_other_set_runs_before_core(self) -> None:
        # TOOL-0887: the set's run rebuilds the game core's linkmap reads.
        result = self.run_recipe(checks=0, listed=0, heads='td')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertLess(result.stdout.index('stub just check-quick td'),
                        result.stdout.index('stub just check-quick\n'))

    def test_a_failed_other_set_fails_the_recipe_after_core_runs(self) -> None:
        result = self.run_recipe(checks=0, listed=0, heads='td', head_checks=4)
        self.assertEqual(result.returncode, 4, result.stderr)
        self.assertIn('stub just check-quick\n', result.stdout)
        self.assertIn('changed: HEAD', result.stdout)


if __name__ == '__main__':
    unittest.main()
