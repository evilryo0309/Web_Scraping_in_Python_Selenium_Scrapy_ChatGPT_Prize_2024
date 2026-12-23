"""Builds index.html, the results page, from the saved data. It asks no website for anything.

Run it from the repo root: python -m linux_kernel_support.page
"""

from pathlib import Path
from statistics import median
from string import Template

from linux_kernel_support.releases import Release
from linux_kernel_support.scrape import DATA, load

HERE = Path(__file__).parent
INDEX = HERE / 'index.html'
TOP_YEARS = 7


def build(releases: list[Release], source: dict[str, str]) -> str:
    ended = [release for release in releases if release.support_ends]
    ordinary = [release for release in ended if not release.lts]
    long_term = [release for release in ended if release.lts]
    longest = max(long_term, key=months)
    return Template((HERE / 'template.html').read_text(encoding='utf-8')).substitute(
        source,
        usual_months=f'{median(map(months, ordinary)):g}',
        longest=longest.version,
        longest_months=months(longest),
        newest=long_term[-1].version,
        newest_months=months(long_term[-1]),
        open_versions=both('、'.join(open_ended(releases)), ' and '.join(open_ended(releases))),
        wide=chart(ended, source['read_on'], 'wide', width=1200, height=430, dot=6),
        narrow=chart(ended, source['read_on'], 'narrow', width=360, height=440, dot=4),
        rows='\n'.join(map(table_row, reversed(releases))),
    )


def months(release: Release) -> int:
    assert release.support_ends, f'{release.version} has no end of support'
    start, end = ((int(day[:4]), int(day[5:7])) for day in (release.released, release.support_ends))
    return (end[0] - start[0]) * 12 + end[1] - start[1]


def open_ended(releases: list[Release]) -> list[str]:
    return [release.version for release in releases if not release.support_ends]


def chart(releases: list[Release], today: str, name: str, width: int, height: int, dot: int) -> str:
    left, right, top, base = 46, width - 14, 30, height - 34
    first, last = int(releases[0].released[:4]), int(today[:4]) + 1

    def x(day: str) -> float:
        year, month, date = map(int, day.split('-'))
        return round(left + (year + (month - 1) / 12 + date / 372 - first) / (last - first) * (right - left), 1)

    def y(length: int) -> float:
        return round(base - length / 12 / TOP_YEARS * (base - top), 1)

    grid = [
        f'<line x1="{left}" x2="{right}" y1="{y(12 * year)}" y2="{y(12 * year)}"/>' for year in range(TOP_YEARS + 1)
    ]
    years = [
        f'<text x="{left - 12}" y="{y(12 * year) + 5}" text-anchor="end">{year}</text>'
        for year in range(1, TOP_YEARS + 1)
    ]
    step = 1 if width > 600 else 4
    dates = [f'<text x="{x(f"{year}-01-01")}" y="{height - 8}">{year}</text>' for year in range(first, last, step)]
    marks = [
        mark(release, today, x(release.released), y(months(release)), base, dot, order)
        for order, release in enumerate(releases)
    ]
    return '\n'.join(
        [
            f'<svg class="chart {name}" viewBox="0 0 {width} {height}" tabindex="0" role="img" aria-labelledby="question">',
            '<g class="grid">',
            *grid,
            '</g>',
            '<g class="axis">',
            *years,
            *dates,
            '</g>',
            *marks,
            '<g class="names">',
            *names(releases, x, y, dot),
            '</g>',
            '</svg>',
        ]
    )


def mark(release: Release, today: str, x: float, y: float, base: float, dot: int, order: int) -> str:
    kinds = ['kernel']
    if release.lts:
        kinds.append('long-term')
    if release.support_ends and release.support_ends > today:
        kinds.append('planned')
    radius = dot if release.lts else dot * 0.6
    return (
        f'<g class="{" ".join(kinds)}" style="--order:{order}" data-version="{release.version}" '
        f'data-released="{release.released}" data-ends="{release.support_ends}" data-months="{months(release)}">'
        f'<line x1="{x}" x2="{x}" y1="{base}" y2="{y}"/><circle cx="{x}" cy="{y}" r="{radius:g}"/></g>'
    )


def names(releases: list[Release], x, y, dot: int) -> list[str]:
    """Names the long-term versions, longest first, and leaves out a name that would touch another mark or name."""
    long_term = sorted((release for release in releases if release.lts), key=months, reverse=True)
    dots = [(x(release.released), y(months(release)), release) for release in long_term]
    placed: list[tuple[float, float]] = []
    drawn = []
    for left, top, release in dots:
        spot = (left, top - dot - 8)
        clear_of_names = all(abs(spot[0] - px) > 34 or abs(spot[1] - py) > 16 for px, py in placed)
        clear_of_dots = all(
            other is release or abs(spot[0] - dx) > 20 + dot or not -dot < spot[1] - dy < 14 + dot
            for dx, dy, other in dots
        )
        if clear_of_names and clear_of_dots:
            placed.append(spot)
            drawn.append(f'<text x="{spot[0]}" y="{round(spot[1], 1)}">{release.version}</text>')
    return drawn


def table_row(release: Release) -> str:
    kind = both('長期支援', 'Long-term') if release.lts else both('一般', 'Ordinary')
    ends, length = (release.support_ends, months(release)) if release.support_ends else ('', '')
    return (
        f'<tr><th scope="row">{release.version}</th><td>{kind}</td><td>{release.released}</td>'
        f'<td>{ends}</td><td>{length}</td></tr>'
    )


def both(chinese: str, english: str) -> str:
    return f'<span class="t" lang="zh-Hant">{chinese}</span><span class="t" lang="en">{english}</span>'


if __name__ == '__main__':
    INDEX.write_text(build(*load(DATA)), encoding='utf-8', newline='\n')
    print(f'Wrote {INDEX}')
