"""Reads Linux kernel releases from Wikipedia's version history page. No network and no files."""

import re
import time
from calendar import month_name
from collections.abc import Iterator
from dataclasses import dataclass

from bs4 import BeautifulSoup, Tag

FIRST_MAJOR = 3
VERSION, RELEASED, SUPPORT_ENDS, NOTES = 'Version', 'Original release date', 'EOL', 'Notes'

NOT_OUT_YET = ('Preview version', 'Future version')
NO_LONGER_SUPPORTED = 'Unsupported'

DATE = re.compile(rf'(?:\d{{1,2}} )?(?:{"|".join(month_name[1:])}) \d{{4}}')
NUMBER = re.compile(r'(?<![\d.])(\d+)\.(\d+)$')
LONG_TERM = re.compile(r'\b(\d+)(?:st|nd|rd|th) LTS release')


class PageChanged(Exception):
    """The page no longer reads the way this scraper expects."""


@dataclass(frozen=True)
class Release:
    """One kernel version. A date is ISO text, `2028-12` when the page gives no day."""

    version: str
    released: str
    support_ends: str | None
    lts: int | None


def read_releases(html: str) -> list[Release]:
    page = BeautifulSoup(html, 'html.parser')
    for footnote in page.select('sup'):
        footnote.decompose()
    tables = page.select('table.wikitable')
    if not tables:
        raise PageChanged('The page has no release table.')
    releases = [read_row(row) for table in tables for row in rows_by_heading(table) if in_scope(row)]
    releases.sort(key=lambda release: number(release.version))
    check_versions(releases)
    check_long_term(releases)
    return releases


def check_nothing_lost(releases: list[Release], saved: list[Release]) -> None:
    """Compares with the last run, which shows a loss at the newest end that one page alone cannot."""
    found = {release.version: release.lts for release in releases}
    lost = [release.version for release in saved if release.version not in found]
    if lost:
        raise PageChanged(f'The last run had versions that this page does not have: {", ".join(lost)}.')
    demoted = [release.version for release in saved if release.lts and not found[release.version]]
    if demoted:
        raise PageChanged(
            f'The last run had these as long-term releases, and this page does not: {", ".join(demoted)}.'
        )


def check_versions(releases: list[Release]) -> None:
    if not releases:
        raise PageChanged(f'The page has no releases from {FIRST_MAJOR}.0 on.')
    found = {number(release.version) for release in releases}
    newest = max(major for major, _ in found)
    for major in range(FIRST_MAJOR, newest + 1):
        minors = {minor for found_major, minor in found if found_major == major}
        for minor in range(max(minors, default=0) + 1):
            if minor not in minors:
                raise PageChanged(f'Version {major}.{minor} is missing from the page.')


def check_long_term(releases: list[Release]) -> None:
    """The page numbers the long-term releases, so a gap means that the wording of a note changed."""
    numbers = {release.lts for release in releases if release.lts}
    if not numbers:
        raise PageChanged('The page names no long-term release.')
    for lts in range(min(numbers), max(numbers)):
        if lts not in numbers:
            raise PageChanged(f'No version is marked as long-term release {lts}.')


def rows_by_heading(table: Tag) -> Iterator[dict[str, Tag]]:
    """Yields each row as heading -> cell, with a cell that spans rows repeated in each of them."""
    head, *body = table.find_all('tr')
    headings = [text(cell) for cell in head.find_all('th')]
    for heading in (VERSION, RELEASED, SUPPORT_ENDS, NOTES):
        if heading not in headings:
            raise PageChanged(f'A release table has no "{heading}" column. Its columns are: {", ".join(headings)}.')
    spanning: dict[int, tuple[int, Tag]] = {}
    for tr in body:
        cells = iter(tr.find_all(['th', 'td']))
        row = {}
        for column, heading in enumerate(headings):
            rows_left, cell = spanning.pop(column, (0, None))
            if cell is None:
                cell = next(cells, None)
                rows_left = int(cell.get('rowspan', 1)) if cell else 0
            if cell is None:
                break
            if rows_left > 1:
                spanning[column] = (rows_left - 1, cell)
            row[heading] = cell
        yield row


def in_scope(row: dict[str, Tag]) -> bool:
    label = text(row.get(VERSION))
    match = NUMBER.search(label)
    return bool(match) and int(match[1]) >= FIRST_MAJOR and not label.startswith(NOT_OUT_YET)


def read_row(row: dict[str, Tag]) -> Release:
    label = text(row[VERSION])
    version = '.'.join(NUMBER.findall(label)[0])
    released = read_date(version, 'release date', row.get(RELEASED))
    support_ends = read_date(version, 'end of support', row.get(SUPPORT_ENDS))
    if released is None:
        raise PageChanged(f'Version {version} has no release date.')
    if support_ends is None and label.startswith(NO_LONGER_SUPPORTED):
        raise PageChanged(f'Version {version} is no longer supported but has no end of support.')
    if support_ends is not None and support_ends[:7] < released[:7]:
        raise PageChanged(f'Version {version} was released on {released}, after its support ended on {support_ends}.')
    long_term = LONG_TERM.search(text(row.get(NOTES)))
    return Release(version, released, support_ends, int(long_term[1]) if long_term else None)


def read_date(version: str, name: str, cell: Tag | None) -> str | None:
    """Reads the last date in the cell's first paragraph.

    3.16 has "until October 2014, then May 2016 to June 2020". A second paragraph holds the date
    of a separate project that keeps a few versions alive for longer.
    """
    words = first_paragraph(cell)
    found = DATE.findall(words)
    if words and not found:
        raise PageChanged(f'The {name} of version {version} is not a date: "{words}".')
    return iso(found[-1]) if found else None


def first_paragraph(cell: Tag | None) -> str:
    if cell is None:
        return ''
    return ' '.join(' '.join(words for words in cell.strings if not words.find_parent('p')).split())


def iso(words: str) -> str:
    if words[0].isdigit():
        return time.strftime('%Y-%m-%d', time.strptime(words, '%d %B %Y'))
    return time.strftime('%Y-%m', time.strptime(words, '%B %Y'))


def text(cell: Tag | None) -> str:
    return cell.get_text(' ', strip=True) if cell else ''


def number(version: str) -> tuple[int, int]:
    major, minor = version.split('.')
    return int(major), int(minor)
