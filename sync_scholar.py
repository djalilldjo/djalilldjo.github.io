"""Update the public bibliography from the latest 100 Scholar records, preserving curated papers."""
from datetime import datetime, timezone
from html import escape
from pathlib import Path
import re
import unicodedata
from urllib.request import Request, urlopen
from lxml import html

USER = 'igqCdz4AAAAJ'
PROFILE = 'https://scholar.google.com/citations?user=' + USER
SOURCE = PROFILE + '&hl=en&sortby=pubdate&pagesize=100'
HERE = Path(__file__).resolve().parent
# Duplicate records for the fairness paper and the preliminary gene network record.
DUPLICATES = {'roLk4NBRz8UC', 'LkGwnXOMwfcC'}
ARTICLE = re.compile(r'<article\b.*?</article>', re.S)


def plain(node):
    return ' '.join(node.text_content().split())


def key(title):
    title = re.sub(r': M\. Ledmi et al\.?$', '', title, flags=re.I)
    return ''.join(c for c in unicodedata.normalize('NFKD', title.lower()) if c.isalnum())


def records(raw):
    page = html.fromstring(raw)
    if plain(page.get_element_by_id('gsc_prf_in')).casefold() != 'abdeldjalil ledmi':
        raise ValueError('Unexpected Google Scholar profile')
    result = {}
    for row in page.xpath('//tr[@class="gsc_a_tr"]'):
        link = row.xpath('.//a[@class="gsc_a_at"]')[0]
        sid = re.search(r'citation_for_view=' + USER + r':([\w-]+)(?:&|$)', link.get('href'))
        if not sid:
            raise ValueError('Unexpected publication link')
        sid = sid[1]
        title = plain(link)
        year = plain(row.xpath('./td[@class="gsc_a_y"]')[0])
        if sid in DUPLICATES or not re.fullmatch(r'(19|20)\d\d', year):
            continue
        authors, venue = [plain(e) for e in row.xpath('.//div[@class="gs_gray"]')][:2]
        venue = re.sub(', ' + year + '$', '', venue)
        count = plain(row.xpath('./td[@class="gsc_a_c"]')[0]).strip('* ')
        if not title or not authors or not key(title):
            raise ValueError('Missing title or author')
        result.setdefault(key(title), (sid, title, year, authors, venue, count))
    if len(result) < 20:
        raise ValueError('Incomplete Scholar response. Existing website left intact.')
    return result


def bibtext(s):
    # Keep external text literal in BibTeX.
    table = {'\\':r'\textbackslash{}', '^':r'\textasciicircum{}', '~':r'\textasciitilde{}'}
    return ''.join(table.get(c, '\\'+c if c in '{}$&#_%' else c) for c in s)


def scholar_item(record, url):
    sid, title, year, authors, venue, count = record
    names = ['others' if n in ('...', '…') else n for n in authors.split(', ')]
    bib = ('@misc{scholar'+sid.encode().hex()+',\n'
           '  title = {{'+bibtext(title)+'}},\n'
           '  author = {'+bibtext(' and '.join(names))+'},\n'
           '  year = {'+year+'},\n'
           '  howpublished = {'+bibtext(venue)+'},\n'
           '  url = {'+url+'}\n}')
    return (f'<article data-year="{year}" data-source="scholar"><time>{year}</time>'
            f'<div><h3><a href="{escape(url)}">{escape(title)} <svg><use href="#up"/></svg></a></h3>\n'
            f'<p>{escape(authors)}</p><p class="venue">{escape(venue)}</p>\n'
            '<div class="cite"><a href="">Google Scholar</a>'
            f'<button type="button" data-bib> BibTeX </button><template>{escape(bib)}</template></div></div></article>')


def sync(raw, folder=HERE):
    incoming = records(raw)
    path = folder/'index.html'
    source = path.read_text('utf8')
    old = ARTICLE.findall(source)
    if len(old) < 24 or '\n'.join(old) not in source:
        raise ValueError('Review the publication markup before updating')
    items = {}
    by_id = {}
    for block in old:
        doc = html.fromstring(block)
        k = key(plain(doc.find('.//h3')))
        items[k] = block
        if doc.get('data-scholar'):
            by_id[doc.get('data-scholar')] = k
    if len(items) != len(old):
        raise ValueError('Duplicate titles in existing bibliography')
    if len(set(items) & set(incoming)) < 12 and len(incoming) < 90:
        raise ValueError('Too few matches to the known author')
    for k, record in incoming.items():
        sid, title, year, authors, venue, count = record
        k = by_id.get(sid, k)
        url = ('https://scholar.google.com/citations?view_op=view_citation&user='
               + USER + '&citation_for_view=' + USER + ':' + sid)
        block = items.get(k, '')
        if not block or 'data-source="scholar"' in block:
            block = scholar_item(record, url)
        block = re.sub(r' data-scholar="[\w-]+"', '', block)
        block = block.replace('<article ', f'<article data-scholar="{sid}" ', 1)
        cited = f' · Cited by {int(count)}' if count.isdecimal() and int(count) else ''
        block, changes = re.subn(r'<a href="[^"]*">Google Scholar[^<]*</a>',
                                  f'<a href="{escape(url)}">Google Scholar{cited}</a>', block)
        if changes != 1:
            raise ValueError('Missing Scholar anchor')
        items[k] = block
    # Keep publications missing from a partial response, and put new papers first in each year.
    blocks = sorted(items.values(), key=lambda b: (
        re.search(r'data-year="(\d{4})"', b)[1], 'data-source="scholar"' in b), reverse=True)
    bibliography = [html.fromstring(b).find('.//template').text_content() for b in blocks]
    if len({b.split(',')[0] for b in bibliography}) != len(blocks):
        raise ValueError('BibTeX key conflict')
    source = source.replace('\n'.join(old), '\n'.join(blocks))
    today = datetime.now(timezone.utc).strftime('%d %b %Y').lstrip('0')
    source = source.replace('https://scholar.google.com/scholar?q=author%3A%22Abdeldjalil+Ledmi%22', PROFILE)
    status = ('<p id="sync-status" style="font-size:14px;margin-top:14px">'
              f'<a href="{PROFILE}" style="color:var(--teal);font-weight:600">Google Scholar ↗</a>'
              f' · Updated {today}</p>')
    if 'id="sync-status"' in source:
        source = re.sub(r'<p id="sync-status".*?</p>', status, source)
    else:
        source = source.replace('<div class="tools">', status+'\n<div class="tools">')
    path.write_text(source, encoding='utf8')
    (folder/'publications.bib').write_text('\n\n'.join(bibliography)+'\n', encoding='utf8')
    print(f'{len(incoming)} distinct dated Scholar records, {len(old)} previous papers, {len(blocks)} published.')


if __name__ == '__main__':
    request = Request(SOURCE, headers={
        'User-Agent': 'LedmiPublications/1.0 (+https://djalilldjo.github.io/)',
        'Accept': 'text/html',
        'Accept-Language': 'en',
    })
    with urlopen(request, timeout=35) as response:
        sync(response.read())

