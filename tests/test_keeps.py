"""The shared exception-file reader: the format and the stale computation."""

from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from tools.tree import keeps  # noqa: E402

COLUMNS = ('side', 'id', 'field', 'note')
HEADER = '# ' + '\t'.join(COLUMNS) + '\n'


class ReaderTests(unittest.TestCase):
    """What a row must look like to be read at all."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name) / 'keep.tsv'

    def read(self, body: str, header: str = HEADER,
             wildcard: tuple[str, ...] = ('field',),
             choices: dict[str, tuple[str, ...]] | None = None) -> keeps.Keeps:
        self.path.write_text(header + body, encoding='utf-8')
        return keeps.read(str(self.path), COLUMNS, wildcard, choices)

    def test_a_missing_file_excuses_nothing(self) -> None:
        keep = keeps.read(str(self.path), COLUMNS)
        self.assertEqual(len(keep), 0)
        self.assertIsNone(keep.match(('en', 'bk_one', 'text')))

    def test_comments_and_blank_lines_are_skipped(self) -> None:
        keep = self.read('# a note about the rows\n\n  \n'
                         'en\tbk_one\ttext\tthe master ships it twice\n')
        self.assertEqual(len(keep), 1)
        self.assertEqual(keep.note(('en', 'bk_one', 'text')),
                         'the master ships it twice')

    def test_a_hash_inside_a_row_is_part_of_the_note(self) -> None:
        keep = self.read('en\tbk_one\ttext\tupstream bug #42\n')
        self.assertEqual(keep.note(('en', 'bk_one', 'text')), 'upstream bug #42')

    def test_the_header_line_is_required(self) -> None:
        with self.assertRaises(ValueError):
            self.read('en\tbk_one\ttext\tnote\n', header='# no columns here\n')

    def test_a_header_naming_other_columns_is_refused(self) -> None:
        with self.assertRaises(ValueError):
            self.read('en\tbk_one\ttext\tnote\n',
                      header='# side\tid\ttopic\tnote\n')

    def test_keys_are_compared_case_folded(self) -> None:
        keep = self.read('en\tBK_One\tText\tupstream duplicate\n')
        self.assertEqual(keep.match(('en', 'bk_one', 'text')),
                         ('en', 'bk_one', 'text'))

    def test_a_key_folds_as_the_engine_folds_an_id(self) -> None:
        # "Órdenes" and "órdenes" are two ids to the game, "BK" and "bk" one.
        keep = self.read('en\tÓrdenes\ttext\tthe capital id\n')
        self.assertEqual(keep.match(keep.key('en', 'Órdenes', 'TEXT')),
                         ('en', 'Órdenes', 'text'))
        self.assertIsNone(keep.match(keep.key('en', 'órdenes', 'text')))
        self.read('en\tÓrdenes\ttext\tone id\nen\tórdenes\ttext\tanother\n')

    def test_a_wildcard_stands_in_for_its_column(self) -> None:
        keep = self.read('en\tbk_one\t*\tevery field of this book\n')
        self.assertEqual(keep.match(('en', 'bk_one', 'name')),
                         ('en', 'bk_one', '*'))
        self.assertIsNone(keep.match(('en', 'bk_two', 'name')))

    def test_an_exact_row_is_preferred_to_the_wildcard(self) -> None:
        keep = self.read('en\tbk_one\t*\tthe rule\n'
                         'en\tbk_one\ttext\tthe row\n')
        self.assertEqual(keep.match(('en', 'bk_one', 'text')),
                         ('en', 'bk_one', 'text'))

    def test_a_wildcard_outside_its_column_is_refused(self) -> None:
        with self.assertRaises(ValueError):
            self.read('en\t*\ttext\tevery book\n')

    def test_a_row_without_a_note_is_refused(self) -> None:
        with self.assertRaises(ValueError):
            self.read('en\tbk_one\ttext\t\n')

    def test_a_row_with_an_empty_key_column_is_refused(self) -> None:
        with self.assertRaises(ValueError):
            self.read('en\t\ttext\tnote\n')

    def test_a_row_with_the_wrong_column_count_is_refused(self) -> None:
        with self.assertRaises(ValueError):
            self.read('en\tbk_one\tnote\n')

    def test_a_value_outside_its_choices_is_refused(self) -> None:
        with self.assertRaises(ValueError):
            self.read('de\tbk_one\ttext\tnote\n', choices={'side': ('en', 'es')})

    def test_two_rows_with_one_key_are_refused(self) -> None:
        with self.assertRaises(ValueError):
            self.read('en\tbk_one\ttext\tfirst\nen\tBK_ONE\ttext\tsecond\n')

    def test_a_note_column_is_required_of_the_caller(self) -> None:
        with self.assertRaises(ValueError):
            keeps.read(str(self.path), ('side', 'id'))

    def test_a_wildcard_column_must_be_a_key_column(self) -> None:
        with self.assertRaises(ValueError):
            keeps.read(str(self.path), COLUMNS, ('topic',))


class StaleTests(unittest.TestCase):
    """A row that excuses nothing, and the line and summary it produces."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name) / 'coverage-keep.tsv'
        self.path.write_text(
            HEADER
            + 'en\tbk_one\ttext\tthe master ships it twice\n'
            + 'es\tbk_two\t*\tSpanish-only book\n', encoding='utf-8')
        self.keep = keeps.read(str(self.path), COLUMNS, ('field',))

    def test_a_used_row_is_not_stale(self) -> None:
        used = {self.keep.match(('en', 'bk_one', 'text'))}
        self.assertEqual([row.shown() for row in self.keep.stale(used)],
                         ['es bk_two *'])

    def test_a_wildcard_rule_is_used_by_the_row_it_excused(self) -> None:
        used = {self.keep.match(('es', 'bk_two', 'name'))}
        self.assertEqual([row.shown() for row in self.keep.stale(used)],
                         ['en bk_one text'])

    def test_nothing_used_leaves_every_row_stale(self) -> None:
        self.assertEqual(len(self.keep.stale(set())), 2)

    def test_a_stale_row_names_its_file_line_key_and_note(self) -> None:
        row = self.keep.stale(set())[0]
        self.assertEqual(row.stale_line('coverage'),
                         'coverage: stale coverage-keep.tsv:2 en bk_one text '
                         'the master ships it twice')

    def test_the_summary_fragment_is_the_same_everywhere(self) -> None:
        self.assertEqual(keeps.summary(2, 0), '2 stale (0 kept)')


class PinnedTests(unittest.TestCase):
    """A pinned column holds the text a row judged, compared exactly."""

    PINNED = ('id', 'topic', 'spanish', 'note')

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name) / 'speaker-sex-keep.tsv'
        self.path.write_text('# ' + '\t'.join(self.PINNED) + '\n'
                             'L1\tHello\t¿No eras un servidor?\tsaid of the player\n',
                             encoding='utf-8')
        self.keep = keeps.read(str(self.path), self.PINNED, pinned=('spanish',))

    def test_a_row_excuses_its_record_while_the_text_is_the_one_judged(self) -> None:
        key = self.keep.key('l1', 'HELLO', '¿No eras un servidor?')
        self.assertEqual(self.keep.match(key), key)
        self.assertEqual(self.keep.stale({key}), [])

    def test_an_edit_leaves_the_row_stale_and_the_finding_unexcused(self) -> None:
        """Intent: a row pinned to text excuses nothing once the text changes.
        Why it exists: rows keyed by id alone kept excusing a reworded line
        unseen, and no one judged the new words.
        Scenario: the line is reworded, or only its case changes."""
        for text in ('¿No eras una servidora?', '¿no eras un servidor?'):
            with self.subTest(text=text):
                self.assertIsNone(self.keep.match(self.keep.key('L1', 'Hello', text)))
                self.assertEqual([row.values for row in self.keep.stale(set())],
                                 [('L1', 'Hello', '¿No eras un servidor?')])

    def test_a_pinned_column_cannot_take_a_wildcard(self) -> None:
        with self.assertRaises(ValueError):
            keeps.read(str(self.path), self.PINNED, ('spanish',), pinned=('spanish',))

    def test_a_pinned_column_must_be_a_key_column(self) -> None:
        with self.assertRaises(ValueError):
            keeps.read(str(self.path), self.PINNED, pinned=('words',))


if __name__ == '__main__':
    unittest.main()
