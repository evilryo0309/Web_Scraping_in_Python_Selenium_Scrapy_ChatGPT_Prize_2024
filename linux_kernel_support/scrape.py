"""Reads one Wikipedia page and saves how long each Linux kernel was supported.

Run it from the repo root: python -m linux_kernel_support.scrape
It exits with 1 and leaves the saved data alone when the page is not what it expects.
"""

import csv
import json
import re
import sys
import time
from collections.abc import Callable
from dataclasses import astuple, dataclass, fields
from datetime import date, datetime, timezone
from pathlib import Path

import requests
from protego import Protego

from linux_kernel_support.releases import PageChanged, Release, check_nothing_lost, read_releases

SITE = 'https://en.wikipedia.org'
TITLE = 'Linux_kernel_version_history'
ROBOTS_URL = f'{SITE}/robots.txt'
PAGE_URL = f'{SITE}/wiki/{TITLE}'
REPO_URL = 'https://github.com/evilryo0309/Web_Scraping_in_Python_Selenium_Scrapy_ChatGPT_Prize_2024'
# Protego looks for a rule's name anywhere in the string it gets, and REPO_URL holds names of other bots,
# such as scrapy. So robots.txt is checked with ROBOTS_NAME alone.
ROBOTS_NAME = 'linux-kernel-support-scraper'
USER_AGENT = f'{ROBOTS_NAME}/1.0 ({REPO_URL}; two requests per run)'
PAUSE_SECONDS = 5
DATA = Path(__file__).parent / 'data'


@dataclass(frozen=True)
class Reply:
    status: int
    text: str


class Refused(Exception):
    """The site did not give the page, or its rules close it to scrapers."""


def run(get: Callable[[str], Reply], wait: Callable[[float], None], folder: Path, today: date) -> int:
    try:
        page = fetch_page(get, wait)
        releases = read_releases(page)
        if (folder / 'releases.csv').exists():
            check_nothing_lost(releases, load(folder)[0])
        source = {'read_on': today.isoformat(), 'revision': revision_url(page)}
    except (Refused, PageChanged, requests.RequestException) as problem:
        print(f'FAILED: {problem} The saved data was not changed.')
        return 1
    save(folder, releases, source)
    print(f'Saved {len(releases)} releases, {sum(r.lts is not None for r in releases)} of them long-term.')
    return 0


def fetch_page(get: Callable[[str], Reply], wait: Callable[[float], None]) -> str:
    rules = Protego.parse(body(get, ROBOTS_URL))
    if not rules.can_fetch(PAGE_URL, ROBOTS_NAME):
        raise Refused(f'{ROBOTS_URL} does not allow {PAGE_URL}.')
    wait(max(PAUSE_SECONDS, rules.crawl_delay(ROBOTS_NAME) or 0))
    return body(get, PAGE_URL)


def body(get: Callable[[str], Reply], url: str) -> str:
    reply = get(url)
    if reply.status != 200:
        raise Refused(f'{url} answered with status {reply.status}.')
    return reply.text


def revision_url(page: str) -> str:
    revision = re.search(r'"wgRevisionId":(\d+)', page)
    if not revision:
        raise PageChanged('The page does not say which revision it is.')
    return f'{SITE}/w/index.php?title={TITLE}&oldid={revision[1]}'


def save(folder: Path, releases: list[Release], source: dict[str, str]) -> None:
    folder.mkdir(exist_ok=True)
    with open(folder / 'releases.csv', 'w', encoding='utf-8', newline='') as file:
        rows = csv.writer(file, lineterminator='\n')
        rows.writerow(field.name for field in fields(Release))
        rows.writerows(astuple(release) for release in releases)
    (folder / 'source.json').write_text(json.dumps(source, indent=2) + '\n', encoding='utf-8', newline='\n')


def load(folder: Path) -> tuple[list[Release], dict[str, str]]:
    with open(folder / 'releases.csv', encoding='utf-8', newline='') as file:
        releases = [
            Release(
                row['version'], row['released'], row['support_ends'] or None, int(row['lts']) if row['lts'] else None
            )
            for row in csv.DictReader(file)
        ]
    return releases, json.loads((folder / 'source.json').read_text(encoding='utf-8'))


def get(url: str) -> Reply:
    """Does not follow a redirect, because a bot check can answer with one and still end in status 200."""
    reply = requests.get(url, headers={'User-Agent': USER_AGENT}, timeout=30, allow_redirects=False)
    return Reply(reply.status_code, reply.text)


if __name__ == '__main__':
    sys.exit(run(get, time.sleep, DATA, datetime.now(timezone.utc).date()))
