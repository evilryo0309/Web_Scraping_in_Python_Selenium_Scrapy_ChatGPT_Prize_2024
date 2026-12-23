import unittest

from bs4 import BeautifulSoup

from linux_kernel_support.page import INDEX, build
from linux_kernel_support.releases import Release
from linux_kernel_support.scrape import DATA, load

SOURCE = {'read_on': '2026-12-23', 'revision': 'https://example.org/revision'}
RELEASES = [
    Release('3.1', '2011-10-24', '2012-01', None),
    Release('3.2', '2012-01-04', '2018-05', 8),
    Release('6.17', '2025-09-28', '2025-12-18', None),
    Release('6.18', '2025-11-30', '2028-12', 26),
    Release('7.2', '2026-08-16', '2026-10-01', None),
    Release('7.3', '2026-10-18', None, 27),
]


class PageTest(unittest.TestCase):
    def setUp(self):
        self.page = BeautifulSoup(build(RELEASES, SOURCE), 'html.parser')
        self.charts = self.page.select('svg.chart')

    def marks(self, chart, kind=''):
        return [mark['data-version'] for mark in chart.select(f'.kernel{kind}')]

    def test_every_chart_draws_each_version_that_has_an_end(self):
        self.assertEqual(len(self.charts), 2)
        for chart in self.charts:
            self.assertEqual(self.marks(chart), ['3.1', '3.2', '6.17', '6.18', '7.2'])
            self.assertEqual(self.marks(chart, '.long-term'), ['3.2', '6.18'])

    def test_marks_an_end_that_is_still_ahead_as_planned(self):
        for chart in self.charts:
            self.assertEqual(self.marks(chart, '.planned'), ['6.18'])

    def test_counts_support_in_calendar_months(self):
        months = {mark['data-version']: mark['data-months'] for mark in self.charts[0].select('.kernel')}

        self.assertEqual(months, {'3.1': '3', '3.2': '76', '6.17': '3', '6.18': '37', '7.2': '2'})

    def test_draws_each_mark_as_high_as_its_months(self):
        for chart in self.charts:
            heights = {}
            for mark in chart.select('.kernel'):
                heights[mark['data-version']] = float(mark.line['y1']) - float(mark.circle['cy'])
            self.assertAlmostEqual(heights['3.2'] / heights['6.18'], 76 / 37, places=1)
            self.assertAlmostEqual(heights['6.17'], heights['3.1'], places=1)

    def test_draws_later_releases_further_right(self):
        for chart in self.charts:
            places = [float(mark.circle['cx']) for mark in chart.select('.kernel')]
            self.assertEqual(places, sorted(places))

    def test_the_summary_names_the_usual_the_longest_and_the_newest(self):
        for language in ('zh-Hant', 'en'):
            summary = self.page.select(f'.lead [lang={language}]')[0].get_text()
            for number in ('3', '3.2', '76', '6.18', '37'):
                self.assertRegex(summary, rf'(?<![\d.]){number}(?![\d.]*\d)')

    def test_the_table_lists_every_version_newest_first(self):
        rows = [[cell.get_text(strip=True) for cell in row.select('th, td')] for row in self.page.select('tbody tr')]

        self.assertEqual([row[0] for row in rows], ['7.3', '7.2', '6.18', '6.17', '3.2', '3.1'])
        self.assertEqual(rows[2][2:], ['2025-11-30', '2028-12', '37'])
        self.assertEqual(rows[0][2:4], ['2026-10-18', ''])

    def test_credits_the_source_and_its_licence(self):
        links = [link['href'] for link in self.page.select('footer a')]

        self.assertIn('https://example.org/revision', links)
        self.assertIn('https://creativecommons.org/licenses/by-sa/4.0/', links)


class SavedPageTest(unittest.TestCase):
    def test_the_page_in_the_repo_is_built_from_the_saved_data(self):
        self.assertEqual(INDEX.read_text(encoding='utf-8'), build(*load(DATA)))


if __name__ == '__main__':
    unittest.main()
