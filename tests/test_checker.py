import contextlib
import io
import json
import random
import subprocess
import unittest
from unittest import mock

from n_number_check import evaluate
from n_number_check.cli import main


class CheckerTests(unittest.TestCase):
    def run_main(self, args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            status = main(args)
        return status, out.getvalue(), err.getvalue()

    def usage(self, args):
        self.assertEqual(self.run_main(args), (2, '', 'usage: n-number-check <file>\n'))

    def help(self, flag):
        self.assertEqual(self.run_main([flag]), (0, 'n-number-check: check one saved U.S. registration number\nusage: n-number-check <file>\n', ''))

    def test_help_short(self): self.help('-h')
    def test_help_long(self): self.help('--help')
    def test_help_not_sole(self): self.usage(['-h', 'samples/clean.txt'])
    def test_zero_arguments(self): self.usage([])
    def test_two_arguments(self): self.usage(['a', 'b'])
    def test_unknown_flag(self): self.usage(['--verbose'])
    def test_dash_prefix_is_usage(self): self.usage(['-file'])
    def test_single_dash_is_filename(self): self.assertEqual(self.run_main(['-']), (1, 'error unreadable\n', ''))
    def test_usage_is_one_line_when_argument_has_newline(self): self.usage(['-bad\nname'])
    def test_help_ignores_columns(self):
        for columns in ('40', '80'):
            with mock.patch.dict('os.environ', {'COLUMNS': columns}): self.help('--help')
    def test_missing_path(self): self.assertEqual(self.run_main(['missing']), (1, 'error unreadable\n', ''))
    def test_directory(self): self.assertEqual(self.run_main(['samples']), (1, 'error unreadable\n', ''))
    def test_symlink(self):
        with mock.patch('n_number_check.cli.os.lstat') as stat, mock.patch('builtins.open') as opener:
            stat.return_value.st_mode = 0o120777
            self.assertEqual(self.run_main(['samples/clean.txt']), (1, 'symlink: samples/clean.txt\n', ''))
            opener.assert_not_called()
    def test_symlink_newline_stays_one_line(self):
        path = 'bad\nname'
        with mock.patch('n_number_check.cli.os.lstat') as stat:
            stat.return_value.st_mode = 0o120777
            self.assertEqual(self.run_main([path]), (1, 'symlink: ' + json.dumps(path)[1:-1] + '\n', ''))
    def test_permission_denied_is_unreadable(self):
        with mock.patch('n_number_check.cli.os.lstat') as stat, mock.patch('builtins.open', side_effect=PermissionError):
            stat.return_value.st_mode = 0o100644
            self.assertEqual(self.run_main(['file']), (1, 'error unreadable\n', ''))

    def subprocess_case(self, module, sample, status, output):
        result = subprocess.run(['python3', '-B', '-m', module, 'samples/' + sample + '.txt'], capture_output=True, text=True)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (status, output, ''))
    def test_subprocess_package_clean(self): self.subprocess_case('n_number_check', 'clean', 0, 'n-number N10000\n')
    def test_subprocess_cli_clean(self): self.subprocess_case('n_number_check.cli', 'clean', 0, 'n-number N10000\n')
    def test_subprocess_package_failing(self): self.subprocess_case('n_number_check', 'failing', 1, 'error bad-letter\n')
    def test_subprocess_cli_failing(self): self.subprocess_case('n_number_check.cli', 'failing', 1, 'error bad-letter\n')
    def test_main_module_guard(self):
        for module in ('n_number_check', 'n_number_check.cli'):
            result = subprocess.run(['python3', '-B', '-m', module, '--help'], capture_output=True, text=True)
            self.assertEqual((result.returncode, result.stdout, result.stderr), (0, 'n-number-check: check one saved U.S. registration number\nusage: n-number-check <file>\n', ''))

    def test_seeded_fuzz(self):
        rng = random.Random(3125)
        for _ in range(4000):
            data = bytes(rng.randrange(256) for _ in range(rng.randrange(0, 70)))
            self.assertEqual(evaluate(data), oracle(data))
    def test_allowlist_fuzz(self):
        rng = random.Random(3125)
        alphabet = b'0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'
        for index in range(4000):
            data = bytes(alphabet[rng.randrange(len(alphabet))] for _ in range(rng.randrange(0, 8)))
            if index % 2 == 0: data += b'\n'
            self.assertEqual(evaluate(data), oracle(data))


def oracle(data):
    if len(data) > 64: return 'error too-large\n'
    if data.endswith(b'\n'): data = data[:-1]
    alphabet = b'0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    if any(c not in alphabet for c in data): return 'error bad-char\n'
    if not data.startswith(b'N'): return 'error bad-prefix\n'
    part = data[1:]
    if not 1 <= len(part) <= 5: return 'error bad-length\n'
    patterns = [(d, s) for d in range(1, 6) for s in range(3) if d + s <= 5]
    if not any(len(part) == d + s and all(c in b'0123456789' for c in part[:d]) and all(c in b'ABCDEFGHIJKLMNOPQRSTUVWXYZ' for c in part[d:]) for d, s in patterns):
        return 'error bad-shape\n'
    if b'I' in part or b'O' in part: return 'error bad-letter\n'
    if part[0] == 48: return 'error bad-zero\n'
    return 'n-number ' + data.decode('ascii') + '\n'


CASES = {
    'too_large_65': ([b'A' * 65], 'too-large'),
    'sixty_four_letters_are_bad_prefix': ([b'A' * 64], 'bad-prefix'),
    'sixty_four_spaces_are_bad_char': ([b' ' * 64], 'bad-char'),
    'sixty_five_with_space_is_too_large': ([b' ' + b'A' * 64], 'too-large'),
    'sixty_four_letters_plus_lf_is_too_large': ([b'A' * 64 + b'\n'], 'too-large'),
    'trailing_lf_accepted': ([b'N10000\n'], None),
    'no_lf_accepted': ([b'N10000'], None),
    'second_lf_is_bad_char': ([b'N10000\n\n'], 'bad-char'),
    'crlf_is_bad_char': ([b'N10000\r\n'], 'bad-char'),
    'trailing_space_is_bad_char': ([b'N10000 ', b'N10000 \n'], 'bad-char'),
    'empty_is_bad_prefix': ([b''], 'bad-prefix'),
    'lone_lf_is_bad_prefix': ([b'\n'], 'bad-prefix'),
    'lowercase_prefix_is_bad_char': ([b'n10000'], 'bad-char'),
    'lowercase_suffix_is_bad_char': ([b'N1000a'], 'bad-char'),
    'hyphen_is_bad_char': ([b'N-'], 'bad-char'),
    'printed_space_is_bad_char': ([b'N 1000A', b'N 100AB'], 'bad-char'),
    'space_beats_length': ([b'N123456 '], 'bad-char'),
    'unicode_digit_is_bad_char': ([b'N\xd9\xa1'], 'bad-char'),
    'high_byte_is_bad_char': ([b'N\x80'], 'bad-char'),
    'digit_prefix_is_bad_prefix': ([b'10000'], 'bad-prefix'),
    'other_letter_prefix_is_bad_prefix': ([b'A10000'], 'bad-prefix'),
    'prefix_beats_length': ([b'1234567'], 'bad-prefix'),
    'lone_n_is_bad_length': ([b'N'], 'bad-length'),
    'six_digits_is_bad_length': ([b'N123456'], 'bad-length'),
    'four_digits_two_letters_is_bad_length': ([b'N1234AB'], 'bad-length'),
    'length_beats_shape': ([b'N123456'], 'bad-length'),
    'length_beats_letter': ([b'N12345I'], 'bad-length'),
    'zero_digits_one_letter_is_bad_shape': ([b'NA'], 'bad-shape'),
    'zero_digits_two_letters_is_bad_shape': ([b'NAB', b'NABCD'], 'bad-shape'),
    'letter_then_digit_is_bad_shape': ([b'N1A2'], 'bad-shape'),
    'three_suffix_letters_is_bad_shape': ([b'N1ABC'], 'bad-shape'),
    'shape_beats_letter': ([b'NI', b'NO'], 'bad-shape'),
    'shape_beats_zero': ([b'N0A2'], 'bad-shape'),
    'bad_letter_i': ([b'N1000I'], 'bad-letter'),
    'bad_letter_o': ([b'N1000O'], 'bad-letter'),
    'bad_letter_either_suffix_slot': ([b'N10IA', b'N10AI'], 'bad-letter'),
    'letter_beats_zero': ([b'N0I'], 'bad-letter'),
    'both_illegal_suffix_letters': ([b'N1IO', b'N1OI'], 'bad-letter'),
    'bad_zero_one_digit': ([b'N0'], 'bad-zero'),
    'bad_zero_later_digit': ([b'N01'], 'bad-zero'),
    'bad_zero_with_suffix': ([b'N0A', b'N0AB'], 'bad-zero'),
    'later_zero_passes': ([b'N10', b'N10A', b'N10AB'], None),
    'example_five_digits': ([b'N10000'], None),
    'example_one_letter': ([b'N1000A'], None),
    'example_two_letters': ([b'N100AB'], None),
    'one_digit_passes': ([b'N1'], None),
    'each_legal_shape': ([b'N1', b'N12', b'N123', b'N1234', b'N12345', b'N1A', b'N12A', b'N123A', b'N1234A', b'N1AB', b'N12AB', b'N123AB'], None),
    'suffix_edges_pass': ([b'N1AH', b'N1AJ', b'N1AN', b'N1AP', b'N1AZ'], None),
    'n_as_suffix_passes': ([b'N1N', b'N1NN'], None),
}


def make_case(inputs, error):
    def test(self):
        for data in inputs:
            with self.subTest(data=data):
                expected = 'error ' + error + '\n' if error else 'n-number ' + data.rstrip(b'\n').decode('ascii') + '\n'
                self.assertEqual(evaluate(data), expected)
    return test


for name, (inputs, error) in CASES.items():
    setattr(CheckerTests, 'test_' + name, make_case(inputs, error))
