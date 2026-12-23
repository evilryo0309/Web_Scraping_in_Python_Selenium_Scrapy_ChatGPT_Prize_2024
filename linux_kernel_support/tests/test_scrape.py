import io
import json
import tempfile
import threading
import unittest
from contextlib import redirect_stdout
from datetime import date
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from linux_kernel_support.scrape import PAGE_URL, ROBOTS_URL, Reply, get, load, run

PAGE = (Path(__file__).parent / 'pages' / 'version_history.html').read_text(encoding='utf-8')
GOOD_PAGE = Reply(200, PAGE)
OPEN_ROBOTS = Reply(200, 'User-agent: *\nDisallow: /w/\n')


class Site:
    """A stand-in for the network that records what the scraper asks for and how long it waits."""

    def __init__(self, page=GOOD_PAGE, robots=OPEN_ROBOTS):
        self.replies = {ROBOTS_URL: robots, PAGE_URL: page}
        self.log = []

    def get(self, url):
        self.log.append(url)
        return self.replies[url]

    def wait(self, seconds):
        self.log.append(seconds)


class RunTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def scrape(self, site):
        printed = io.StringIO()
        with redirect_stdout(printed):
            code = run(site.get, site.wait, self.folder, date(2026, 12, 23))
        return code, printed.getvalue()

    def test_saves_the_releases_and_where_they_came_from(self):
        code, printed = self.scrape(Site())

        self.assertEqual(code, 0)
        self.assertIn('86', printed)
        lines = (self.folder / 'releases.csv').read_text(encoding='utf-8').splitlines()
        self.assertEqual(lines[0], 'version,released,support_ends,lts')
        self.assertIn('6.18,2025-11-30,2028-12,26', lines)
        self.assertEqual(lines[-1], '7.4,2026-12-20,,')
        source = json.loads((self.folder / 'source.json').read_text(encoding='utf-8'))
        self.assertEqual(
            source,
            {
                'read_on': '2026-12-23',
                'revision': 'https://en.wikipedia.org/w/index.php?title=Linux_kernel_version_history&oldid=1392574015',
            },
        )

    def test_loads_what_it_saved(self):
        self.scrape(Site())

        releases, source = load(self.folder)

        self.assertEqual((len(releases), releases[0].lts, releases[-1].support_ends), (86, 7, None))
        self.assertEqual(source['read_on'], '2026-12-23')

    def test_asks_for_the_rules_then_waits_then_asks_for_one_page(self):
        site = Site()

        self.scrape(site)

        self.assertEqual(site.log, [ROBOTS_URL, 5, PAGE_URL])

    def test_waits_as_long_as_the_site_asks(self):
        site = Site(robots=Reply(200, 'User-agent: *\nCrawl-delay: 20\n'))

        self.scrape(site)

        self.assertEqual(site.log[1], 20)

    def test_does_not_ask_for_a_page_that_the_rules_close(self):
        site = Site(robots=Reply(200, 'User-agent: *\nDisallow: /wiki/Linux*history\n'))

        code, printed = self.scrape(site)

        self.assertEqual((code, site.log), (1, [ROBOTS_URL]))
        self.assertIn('robots.txt', printed)

    def test_ignores_rules_for_another_bot_whose_name_is_in_the_repo_url(self):
        site = Site(robots=Reply(200, 'User-agent: Scrapy\nCrawl-delay: 20\nDisallow: /\n\nUser-agent: *\nAllow: /\n'))

        code, _ = self.scrape(site)

        self.assertEqual((code, site.log), (0, [ROBOTS_URL, 5, PAGE_URL]))

    def test_obeys_rules_that_name_this_scraper(self):
        site = Site(robots=Reply(200, 'User-agent: linux-kernel-support-scraper\nDisallow: /\n'))

        code, _ = self.scrape(site)

        self.assertEqual((code, site.log), (1, [ROBOTS_URL]))

    def test_stops_when_the_rules_cannot_be_read(self):
        site = Site(robots=Reply(503, ''))

        code, _ = self.scrape(site)

        self.assertEqual((code, site.log), (1, [ROBOTS_URL]))

    def test_fails_on_a_redirect_instead_of_reading_another_page(self):
        code, printed = self.scrape(Site(page=Reply(302, '')))

        self.assertEqual(code, 1)
        self.assertIn('302', printed)

    def test_a_changed_page_fails_and_leaves_the_saved_data_alone(self):
        self.scrape(Site())
        before = {path.name: path.read_bytes() for path in self.folder.iterdir()}
        changed = PAGE.replace('<abbr title="End of Life">EOL</abbr>', 'Support window')

        code, printed = self.scrape(Site(page=Reply(200, changed)))

        self.assertEqual(code, 1)
        self.assertIn('FAILED', printed)
        self.assertIn('EOL', printed)
        self.assertEqual({path.name: path.read_bytes() for path in self.folder.iterdir()}, before)

    def test_fails_when_the_page_lost_the_newest_table_since_the_last_run(self):
        self.scrape(Site())
        start, end = PAGE.index('<table'), PAGE.index('</table>') + len('</table>')

        code, printed = self.scrape(Site(page=Reply(200, PAGE[:start] + PAGE[end:])))

        self.assertEqual(code, 1)
        self.assertIn('7.0, 7.1, 7.2, 7.3, 7.4', printed)


class GetTest(unittest.TestCase):
    def test_names_itself_and_its_repo_and_does_not_follow_a_redirect(self):
        agents = []

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                agents.append(self.headers['User-Agent'])
                self.send_response(302)
                self.send_header('Location', '/elsewhere')
                self.end_headers()

            def log_message(self, format, *args):
                pass

        server = HTTPServer(('127.0.0.1', 0), Handler)
        self.addCleanup(server.server_close)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)

        reply = get(f'http://127.0.0.1:{server.server_port}/')

        self.assertEqual(reply.status, 302)
        repo = 'https://github.com/evilryo0309/Web_Scraping_in_Python_Selenium_Scrapy_ChatGPT_Prize_2024'
        self.assertEqual(agents, [f'linux-kernel-support-scraper/1.0 ({repo}; two requests per run)'])


if __name__ == '__main__':
    unittest.main()
