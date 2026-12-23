import re
import unittest
from pathlib import Path

from linux_kernel_support.releases import PageChanged, check_nothing_lost, read_releases

PAGE = (Path(__file__).parent / 'pages' / 'version_history.html').read_text(encoding='utf-8')


def release(version, page=PAGE):
    return next(r for r in read_releases(page) if r.version == version)


class ReadsTheSavedPage(unittest.TestCase):
    def test_reads_every_version_from_3_0_to_7_4_oldest_first(self):
        versions = [r.version for r in read_releases(PAGE)]

        self.assertEqual(versions[:2], ['3.0', '3.1'])
        self.assertEqual(versions[-2:], ['7.3', '7.4'])
        self.assertEqual(len(versions), 20 + 21 + 20 + 20 + 5)

    def test_reads_the_dates_of_an_ordinary_version(self):
        kernel = release('6.17')

        self.assertEqual((kernel.released, kernel.support_ends, kernel.lts), ('2025-09-28', '2025-12-18', None))

    def test_reads_a_long_term_version_whose_end_has_no_day(self):
        kernel = release('6.18')

        self.assertEqual((kernel.released, kernel.support_ends, kernel.lts), ('2025-11-30', '2028-12', 26))

    def test_leaves_the_end_open_for_a_version_that_has_none_yet(self):
        self.assertIsNone(release('7.4').support_ends)

    def test_does_not_count_the_longer_support_of_another_project(self):
        self.assertEqual(release('6.1').support_ends, '2027-12')

    def test_takes_the_last_date_when_support_stopped_and_started_again(self):
        self.assertEqual(release('3.16').support_ends, '2020-06')

    def test_skips_a_version_that_is_not_out_yet(self):
        page = PAGE.replace('Latest version:</span> <span>7.4', 'Preview version:</span> <span>7.4')

        self.assertEqual(read_releases(page)[-1].version, '7.3')


class NoticesAChangedPage(unittest.TestCase):
    def assert_page_changed(self, page, *words):
        with self.assertRaises(PageChanged) as caught:
            read_releases(page)
        for word in words:
            self.assertIn(word, str(caught.exception))

    def test_reads_the_same_dates_when_a_column_is_added(self):
        page = PAGE.replace('<th>Version</th>', '<th>Version</th><th>Codename</th>')
        page = re.sub(r'(<td class="templateVersion.*?</td>)', r'\1<td>Baby Opossum Posse</td>', page)

        self.assertEqual(read_releases(page), read_releases(PAGE))

    def test_names_the_heading_that_is_gone(self):
        page = PAGE.replace('<abbr title="End of Life">EOL</abbr>', 'Support window')

        self.assert_page_changed(page, 'EOL', 'Support window')

    def test_fails_when_a_bot_check_comes_back_instead_of_the_page(self):
        self.assert_page_changed('<html><body><h1>Are you a robot?</h1></body></html>', 'no release table')

    def test_fails_when_the_tables_are_empty(self):
        page = re.sub(r'(</th></tr>).*?(</tbody>)', r'\1\2', PAGE, flags=re.DOTALL)

        self.assert_page_changed(page, 'no releases')

    def test_names_a_version_that_is_missing_from_the_middle(self):
        page = PAGE.replace('Unsupported:</span> 5.7</td>', 'Unsupported:</span> five seven</td>')

        self.assert_page_changed(page, '5.7')

    def test_names_the_version_whose_release_date_cannot_be_read(self):
        page = PAGE.replace('28 September 2025', '2025/9/28')

        self.assert_page_changed(page, '6.17', '2025/9/28')

    def test_names_an_old_version_that_lost_its_end_date(self):
        page = PAGE.replace('<td>18 December 2025</td>', '<td></td>')

        self.assert_page_changed(page, '6.17', 'no end of support')

    def test_names_a_version_whose_support_ends_before_it_starts(self):
        page = PAGE.replace('<td>18 December 2025</td>', '<td>18 December 2015</td>')

        self.assert_page_changed(page, '6.17', '2015-12-18')

    def test_fails_when_a_long_term_note_is_reworded(self):
        page = PAGE.replace('24th LTS release', 'Long-term release')

        self.assert_page_changed(page, 'long-term release 24')

    def test_fails_when_every_long_term_note_is_reworded(self):
        page = PAGE.replace(' LTS release', ' long-term release')

        self.assert_page_changed(page, 'no long-term release')


class ComparesWithTheLastRun(unittest.TestCase):
    def test_names_the_versions_that_the_new_run_lost(self):
        saved = read_releases(PAGE)

        with self.assertRaises(PageChanged) as caught:
            check_nothing_lost(saved[:-5], saved)

        self.assertIn('7.0, 7.1, 7.2, 7.3, 7.4', str(caught.exception))

    def test_names_a_long_term_version_that_the_new_run_reads_as_ordinary(self):
        saved = read_releases(PAGE)
        reworded = read_releases(PAGE.replace('26th LTS release', 'Long-term release'))

        with self.assertRaises(PageChanged) as caught:
            check_nothing_lost(reworded, saved)

        self.assertIn('6.18', str(caught.exception))

    def test_accepts_a_run_that_only_adds_a_version(self):
        saved = read_releases(PAGE)

        self.assertIsNone(check_nothing_lost(saved, saved[:-1]))


if __name__ == '__main__':
    unittest.main()
