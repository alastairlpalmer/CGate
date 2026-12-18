"""Import from Yardman: the report files of Yardman, read and checked, then
saved as one batch (docs/YARDMAN_IMPORT_PLAN.md).

1. ``read_files``: each file is known from its first row (the column
   names). Nothing in the database is read or written. The result is
   plain data (JSON), kept in the batch row until Import or Cancel.
2. ``build``: the plan. Which owners, horses, locations, rates and stays
   are new, which are in the yard already, and each problem. It reads the
   yard, and writes nothing.
3. ``save``: the plan, in one transaction, for the current yard. The batch
   keeps only the ids of what it made, for ``undo``.
4. ``undo``: in the first 14 days, delete what the batch made, except a
   record that has other records now (an invoice, a vaccination, a stay
   that the import did not make).
"""

from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from django.db import transaction
from django.utils import timezone

MAX_BYTES = 2 * 1024 * 1024
MAX_ROWS = 2000
MAX_FILES = 10
UNDO_DAYS = 14
NOTE_LIMIT = 2000

NOT_KNOWN_OWNER = 'Owner not known'
NOT_KNOWN_SITE = 'Not known'
NOT_KNOWN_LOCATION = 'Location not known'
AWAY_RATE = 'Away (temp)'
NOT_KNOWN_RATE = 'Keep not known'

AWAY_STAY = 'stay'   # an "Away (temp)" horse: a stay at its field, at £0
AWAY_LEFT = 'left'   # an "Away (temp)" horse: a horse that has left the yard


class ImportError_(Exception):
    """A file as a whole cannot be read."""


# ---------------------------------------------------------------------------
# The files
# ---------------------------------------------------------------------------

def _key(text):
    return re.sub(r'[^a-z0-9]', '', (text or '').lower())


# Each kind of file, the column names (tidied) that it must have, and the
# name people see. The first kind that fits wins, so the kind with more
# columns comes first.
KINDS = [
    ('invoice_period', {'yard', 'horse', 'keepstatus', 'from', 'to', 'owner'},
     'Horses keep history by invoice period'),
    ('keep_history', {'horse', 'keepdates', 'keep'}, 'Horses keep history'),
    ('by_location', {'location', 'horse', 'owners'}, 'Horses by location'),
    ('holdings', {'ownername', 'horsename', 'owned'}, 'Owner holdings by owner'),
    ('by_name', {'horsename', 'currentownership', 'currentkeepstatus'}, 'Horses by name'),
]
KIND_LABELS = {kind: label for kind, _columns, label in KINDS}


def decode(raw: bytes) -> str:
    """UTF-8 (with or without the mark Excel adds), then Windows, then Latin-1."""
    for encoding in ('utf-8-sig', 'cp1252', 'latin-1'):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise ImportError_('The file cannot be read.')  # pragma: no cover - latin-1 reads any byte


# ---------------------------------------------------------------------------
# Excel: a report that was opened in Excel and saved as .xlsx
# ---------------------------------------------------------------------------

_XLSX_NS = {'m': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main',
            'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
            'p': 'http://schemas.openxmlformats.org/package/2006/relationships'}
# Excel's own number formats that show a date.
_XLSX_DATE_FORMATS = set(range(14, 23)) | {45, 46, 47}
_XLSX_MAX_XML = 20 * 1024 * 1024   # the unzipped size of one part


def is_xlsx(raw: bytes) -> bool:
    return raw[:4] == b'PK\x03\x04'


def _xlsx_part(book, path):
    import xml.etree.ElementTree as ET  # nosec B405
    try:
        info = book.getinfo(path)
    except KeyError:
        return None
    if info.file_size > _XLSX_MAX_XML:
        raise ImportError_('The Excel file is too large.')
    xml = book.read(info)
    # An Excel part never has a DOCTYPE. Refusing one refuses every entity
    # attack (entity expansion, external entities) before the parser runs.
    if b'<!DOCTYPE' in xml.upper() or b'<!ENTITY' in xml.upper():
        raise ImportError_('The Excel file cannot be read.')
    return ET.fromstring(xml)  # nosec B314


def _xlsx_date_styles(book):
    """The cell styles (by index) that show a number as a date."""
    styles = _xlsx_part(book, 'xl/styles.xml')
    if styles is None:
        return set()
    custom = {}
    for fmt in styles.iterfind('m:numFmts/m:numFmt', _XLSX_NS):
        code = re.sub(r'"[^"]*"|\[[^]]*\]', '', fmt.get('formatCode', '')).lower()
        custom[int(fmt.get('numFmtId', 0))] = bool(re.search(r'[dy]', code))
    found = set()
    for index, xf in enumerate(styles.iterfind('m:cellXfs/m:xf', _XLSX_NS)):
        fmt_id = int(xf.get('numFmtId', 0))
        if fmt_id in _XLSX_DATE_FORMATS or custom.get(fmt_id):
            found.add(index)
    return found


def _xlsx_number(text, is_date):
    try:
        value = float(text)
    except ValueError:
        return text
    if is_date:
        day = date(1899, 12, 30) + timedelta(days=int(value))
        return f'{day:%d/%m/%Y}'
    return str(int(value)) if value.is_integer() else f'{value:.2f}'.rstrip('0')


def xlsx_text(name: str, raw: bytes) -> str:
    """The first sheet of an Excel file, as CSV text. Raises ImportError_."""
    import zipfile

    try:
        book = zipfile.ZipFile(io.BytesIO(raw))
        workbook = _xlsx_part(book, 'xl/workbook.xml')
        if workbook is None:
            raise ImportError_(f'{name} is not an Excel file.')
        sheet = workbook.find('m:sheets/m:sheet', _XLSX_NS)
        rels = _xlsx_part(book, 'xl/_rels/workbook.xml.rels')
        target = 'worksheets/sheet1.xml'
        if sheet is not None and rels is not None:
            rel_id = sheet.get(f'{{{_XLSX_NS["r"]}}}id')
            for rel in rels.iterfind('p:Relationship', _XLSX_NS):
                if rel.get('Id') == rel_id:
                    target = rel.get('Target', target)
        path = target.lstrip('/') if target.startswith('/') else f'xl/{target}'
        sheet_xml = _xlsx_part(book, path)
        if sheet_xml is None:
            raise ImportError_(f'{name} has no sheet.')
        strings_xml = _xlsx_part(book, 'xl/sharedStrings.xml')
        strings = [] if strings_xml is None else [
            ''.join(t.text or '' for t in item.iter(f'{{{_XLSX_NS["m"]}}}t'))
            for item in strings_xml.iterfind('m:si', _XLSX_NS)]
        date_styles = _xlsx_date_styles(book)
    except (zipfile.BadZipFile, KeyError, ValueError, SyntaxError) as error:
        raise ImportError_(f'{name} cannot be read as an Excel file.') from error

    out = io.StringIO()
    writer = csv.writer(out)
    for count, row in enumerate(sheet_xml.iterfind('m:sheetData/m:row', _XLSX_NS)):
        if count > MAX_ROWS + 1:
            raise ImportError_(f'{name} has more than {MAX_ROWS} rows.')
        cells = {}
        for cell in row.iterfind('m:c', _XLSX_NS):
            ref = re.match(r'[A-Z]+', cell.get('r', '')) if cell.get('r') else None
            column = 0
            for letter in (ref.group() if ref else ''):
                column = column * 26 + ord(letter) - 64
            column = column - 1 if ref else len(cells)
            kind, value = cell.get('t', 'n'), cell.find('m:v', _XLSX_NS)
            text = value.text if value is not None and value.text else ''
            if kind == 's':
                text = strings[int(text)] if text.isdigit() and int(text) < len(strings) else ''
            elif kind == 'inlineStr':
                text = ''.join(t.text or '' for t in cell.iter(f'{{{_XLSX_NS["m"]}}}t'))
            elif kind == 'n' and text:
                text = _xlsx_number(text, int(cell.get('s', 0)) in date_styles)
            if column < 200:
                cells[column] = text
        writer.writerow([cells.get(i, '') for i in range(max(cells) + 1)] if cells else [])
    return out.getvalue()


def read_file(name: str, raw: bytes) -> tuple[str, list[dict]]:
    """(kind, rows) of one file: a CSV file, or an Excel (.xlsx) file. Each
    row is a dict of tidied column name to text. Raises ImportError_."""
    if len(raw) > MAX_BYTES:
        raise ImportError_(f'{name} is larger than 2 MB.')
    text = xlsx_text(name, raw) if is_xlsx(raw) else decode(raw)
    if not text.strip():
        raise ImportError_(f'{name} is empty.')
    reader = csv.reader(io.StringIO(text, newline=''))
    try:
        header = [_key(cell) for cell in next(reader)]
        kind = next((k for k, columns, _label in KINDS if columns <= set(header)), None)
        if kind is None:
            raise ImportError_(
                f'{name} is not a Yardman report that this tool knows. Upload the reports '
                f'"Horses by name", "Horses by location", "Owner holdings", "Horses keep history" '
                f'or "Horses keep history by invoice period", as CSV or Excel files.'
            )
        rows = []
        for cells in reader:
            if not any(cell.strip() for cell in cells):
                continue
            if len(rows) >= MAX_ROWS:
                raise ImportError_(f'{name} has more than {MAX_ROWS} rows.')
            rows.append({column: (cell or '') for column, cell in zip(header, cells)})
    except csv.Error as error:
        raise ImportError_(f'{name}: line {reader.line_num} cannot be read ({error}).') from error
    except StopIteration as error:
        raise ImportError_(f'{name} is empty.') from error
    return kind, rows


# ---------------------------------------------------------------------------
# The values in the cells
# ---------------------------------------------------------------------------

def _spaces(text):
    return ' '.join((text or '').split())


def parse_date(text):
    """A date as Yardman writes it: 23/09/2026, 23/09/26 or 15-Apr-26."""
    text = (text or '').strip()
    for form in ('%d/%m/%Y', '%d/%m/%y', '%d-%b-%y', '%d-%b-%Y', '%Y-%m-%d'):
        try:
            return datetime.strptime(text, form).date()
        except ValueError:
            continue
    return None


_SINCE = re.compile(r'\s*since\s+(\S+)\s*$', re.IGNORECASE)


def split_since(text):
    """("Mr Andrew Hine", date) from "Mr Andrew Hine since 09/09/2025"."""
    text = (text or '').strip()
    found = _SINCE.search(text)
    if not found:
        return _spaces(text), None
    return _spaces(text[:found.start()]), parse_date(found.group(1))


TITLES = {'mr', 'mrs', 'ms', 'miss', 'dr', 'mx', 'master', 'sir', 'lady', 'lord', 'prof', 'rev'}
# A rate or a note that Yardman adds after a name: "Mr Mikey Howe 3.50",
# "Mr Antonino Menard 4.72 incl vat".
_NAME_TAIL = re.compile(r'\s+£?\d+(?:\.\d+)?(?:\s+(?:incl|inc|excl|ex|plus)\.?\s*vat)?\s*$', re.IGNORECASE)


def owner_name(text):
    """The owner's name as people read it, or ''. "Hine, Mr Andrew" and
    "Mr Andrew  Hine 3.50" are both "Mr Andrew Hine"."""
    name = _spaces(text).strip(' ,')
    if ',' in name:
        surname, _comma, rest = name.partition(',')
        surname, rest = surname.strip(), rest.strip()
        name = f'{rest} {surname}' if rest else surname
    name = _NAME_TAIL.sub('', _spaces(name)).strip(' ,')
    words = name.split(' ')
    if words and words[0].lower().rstrip('.') in TITLES:
        words[0] = words[0][:1].upper() + words[0][1:].lower()
    return ' '.join(words)[:200] if name else ''


def owner_key(name):
    """The same key for "Mr Andrew Hine", "andrew hine" and "Hine, Mr Andrew"."""
    words = owner_name(name).lower().split()
    if len(words) > 1 and words[0].rstrip('.') in TITLES:
        words = words[1:]
    return ' '.join(words)


def horse_key(name):
    return _spaces(name).lower()


def split_outside_brackets(text):
    """"GG (grey, navy rug), 9yo grey mare, " → ['GG (grey, navy rug)', '9yo grey mare', '']."""
    parts, current, depth = [], [], 0
    for char in text:
        if char == '(':
            depth += 1
        elif char == ')':
            depth = max(depth - 1, 0)
        if char == ',' and depth == 0:
            parts.append(''.join(current).strip())
            current = []
        else:
            current.append(char)
    parts.append(''.join(current).strip())
    return parts


COLOURS = {
    'bay': 'bay', 'b': 'bay', 'bay/brown': 'bay', 'b/br': 'bay',
    'chestnut': 'chestnut', 'chesnut': 'chestnut', 'ch': 'chestnut',
    'grey': 'grey', 'gray': 'grey', 'gr': 'grey',
    'black': 'black', 'bl': 'black', 'blk': 'black',
    'brown': 'brown', 'br': 'brown',
    'palomino': 'palomino', 'pal': 'palomino',
    'skewbald': 'skewbald', 'sk': 'skewbald',
    'piebald': 'piebald', 'pb': 'piebald',
    'roan': 'roan', 'ro': 'roan',
    'dun': 'dun', 'cream': 'cream', 'cr': 'cream',
    'unknown': '', 'other': 'other',
}
# "horse" (h) is an entire male in UK records.
SEXES = {
    'mare': 'mare', 'm': 'mare',
    'gelding': 'gelding', 'g': 'gelding',
    'horse': 'stallion', 'h': 'stallion', 'stallion': 'stallion', 's': 'stallion',
    'colt': 'colt', 'c': 'colt', 'yearling colt': 'colt',
    'filly': 'filly', 'f': 'filly', 'yearling filly': 'filly',
}
_AGE = re.compile(r'^(\d+)\s*yo\b\s*', re.IGNORECASE)
UNKNOWN_AGE = 126  # Yardman's age for a horse with no date of birth


def parse_description(text):
    """{'age', 'color', 'sex'} from "13yo grey gelding" or "21yo b m", or
    None when the text is not a description."""
    text = _spaces(text).lower()
    age = None
    found = _AGE.match(text)
    if found:
        number = int(found.group(1))
        age = None if number >= UNKNOWN_AGE or number > 60 else number
        text = text[found.end():]
    words = text.split()
    colour = sex = None
    if words and ' '.join(words) in SEXES:
        sex = SEXES[' '.join(words)]
    elif words and words[0] in COLOURS:
        colour = COLOURS[words[0]]
        rest = ' '.join(words[1:])
        sex = SEXES.get(rest, '' if not rest else None)
    if not found and (colour is None or sex is None):
        return None
    return {'age': age, 'color': colour or '', 'sex': sex or ''}


_BY = re.compile(r'^\s*by\s+(.+?)(?:\s+out\s+of\s+(.+))?\s*$', re.IGNORECASE)
_OUT_OF = re.compile(r'^\s*out\s+of\s+(.+?)\s*$', re.IGNORECASE)


def parse_breeding(text):
    """(sire, dam) from "By Silvano out of Straight Mover (Beveled)"."""
    text = _spaces(text)
    sire = dam = ''
    found = _BY.match(text)
    if found:
        sire, dam = found.group(1), found.group(2) or ''
    else:
        found = _OUT_OF.match(text)
        if found:
            dam = found.group(1)
    # "herah (heraldik)": the name in brackets is the dam's sire.
    dam = re.sub(r'\s*\(.*\)\s*$', '', dam).strip()
    sire = re.sub(r'\s*\(.*\)\s*$', '', sire).strip()
    return sire[:200], dam[:200]


_NO_PASSPORT = re.compile(r'\s*[-–]?\s*\(?\bno passport\b\)?', re.IGNORECASE)


def tidy_horse_name(raw):
    """(name, has_passport): "Cera- no passport" is ("Cera", False)."""
    name = _spaces(raw)
    if _NO_PASSPORT.search(name):
        name = _spaces(_NO_PASSPORT.sub(' ', name)).strip(' -')
        return name[:200], False
    return name[:200], True


def parse_horse_cell(text):
    """The "HorseName" cell of "Horses by name": "Name, 13yo grey gelding,
    By X out of Y". A name can have a comma, so the description is found
    first and the name is all before it."""
    parts = split_outside_brackets(_spaces(text))
    for index in range(1, len(parts)):
        description = parse_description(parts[index])
        if description is not None:
            return {
                'raw_name': ', '.join(parts[:index]),
                **description,
                'breeding': ', '.join(p for p in parts[index + 1:] if p)[:1000],
            }
    return {'raw_name': parts[0] if parts else '', 'age': None, 'color': '', 'sex': '', 'breeding': ''}


_DAYS = re.compile(r'\s*\(\d+\s*days?\)\s*$', re.IGNORECASE)
_MONEY = re.compile(
    r'\s*@?\s*£\s*(\d+(?:\.\d+)?)\s*(?:per\s*day|/\s*day|a\s*day|pd|p/d|day)?',
    re.IGNORECASE,
)
_AT_MONEY = re.compile(r'\s*@\s*(\d+(?:\.\d+)?)\s*(?:per\s*day|/\s*day|pd|day)?', re.IGNORECASE)


def parse_keep(text):
    """A Yardman keep: {'name', 'rate' (text, or ''), 'away', 'gone'}.

    "Grass Livery incl hay @£5.5 per day" → "Grass Livery incl hay", "5.50".
    "*Away (temp)" is away, at no charge. "*Gone" means the horse left.
    """
    text = _DAYS.sub('', _spaces(text)).replace('\ufffd', '£')
    plain = text.lstrip('*').strip()
    lower = plain.lower()
    if lower.startswith('away'):
        return {'name': AWAY_RATE, 'rate': '0.00', 'away': True, 'gone': False}
    if lower.startswith('gone'):
        return {'name': 'Gone', 'rate': '', 'away': False, 'gone': True}
    found = _MONEY.search(plain) or _AT_MONEY.search(plain)
    rate = ''
    name = plain
    if found:
        try:
            rate = str(Decimal(found.group(1)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))
        except InvalidOperation:  # pragma: no cover - the pattern has digits only
            rate = ''
        name = (plain[:found.start()] + ' ' + plain[found.end():])
    name = _spaces(name).strip(' -@,:')
    return {'name': name[:100] or plain[:100], 'rate': rate, 'away': False, 'gone': False}


def split_locations(names):
    """{raw name: (site, field)} for the Location cells of a yard.

    "Somerford - The Banks" splits at the dash. "Colgate The Big Field"
    has no dash: the first words that it shares with another location (or
    with a site before a dash) are the site. A name that shares nothing is
    both the site and the field.
    """
    names = sorted({_spaces(n) for n in names if _spaces(n)})
    result, sites = {}, set()
    for name in names:
        if ' - ' in name:
            site, _dash, place = name.partition(' - ')
            result[name] = (site.strip(), place.strip())
            sites.add(site.strip().lower())
    others = [n for n in names if n not in result]
    for name in others:
        words = name.split(' ')
        site = ''
        for length in range(len(words) - 1, 0, -1):
            prefix = ' '.join(words[:length])
            shared = prefix.lower() in sites or any(
                other != name and (other.lower() + ' ').startswith(prefix.lower() + ' ')
                for other in others
            )
            if shared:
                site = prefix
                break
        result[name] = (site, name[len(site):].strip()) if site else (name, name)
    return {name: (site[:100], place[:200]) for name, (site, place) in result.items()}


def is_unspecified(location):
    return not _spaces(location) or _spaces(location).lower() in ('(unspecified)', 'unspecified', 'none')


# ---------------------------------------------------------------------------
# read_files: the files, made into one list of horses (plain data)
# ---------------------------------------------------------------------------

def _iso(day):
    return day.isoformat() if day else ''


def _new_horse(raw_name):
    name, has_passport = tidy_horse_name(raw_name)
    return {
        'key': horse_key(raw_name), 'name': name, 'has_passport': has_passport,
        'age': None, 'color': '', 'sex': '', 'breeding': '', 'sire': '', 'dam': '',
        'owners': [],          # [[name, share text]]
        'owner_since': '',
        'keep': None,          # parse_keep()
        'keep_since': '',
        'location': '',
        'location_since': '',
        'box': '',
        'history': [],         # lines of the note
        'not_invoiced': False,
        'sources': [],
    }


class _Horses:
    """The horses of all the files, found by name and, when two horses have
    the same name, by owner."""

    def __init__(self):
        self.items = []
        self.by_name = {}

    def add(self, raw_name):
        horse = _new_horse(raw_name)
        self.items.append(horse)
        self.by_name.setdefault(horse['key'], []).append(horse)
        return horse

    def find(self, raw_name, owner='', strict=False):
        """The horse of that name. When two horses have the name, the one of
        that owner. ``strict``: the owner must match also when one horse has
        the name (a file that adds horses: a second horse of the same name)."""
        found = self.by_name.get(horse_key(raw_name), [])
        if not owner or (len(found) == 1 and not (strict and found[0]['owners'])):
            return found[0] if len(found) == 1 else None
        mine = [h for h in found if any(owner_key(name) == owner_key(owner) for name, _share in h['owners'])]
        return mine[0] if len(mine) == 1 else None


def _describe(horse, description):
    if description:
        for key in ('age', 'color', 'sex'):
            if description.get(key) not in (None, '') and horse.get(key) in (None, ''):
                horse[key] = description[key]


def _breed(horse, breeding):
    breeding = _spaces(breeding)
    if breeding and not horse['breeding']:
        horse['breeding'] = breeding[:1000]
        horse['sire'], horse['dam'] = parse_breeding(breeding)


def read_files(files):
    """The files [(name, bytes)] made into plain data. Raises ImportError_."""
    if not files:
        raise ImportError_('Choose one or more Yardman files.')
    if len(files) > MAX_FILES:
        raise ImportError_(f'Upload at most {MAX_FILES} files at one time.')
    by_kind, names = {}, []
    for name, raw in files:
        kind, rows = read_file(name, raw)
        if kind in by_kind:
            raise ImportError_(f'Two files are "{KIND_LABELS[kind]}". Upload each report one time.')
        by_kind[kind] = rows
        names.append({'name': name[:255], 'kind': kind, 'label': KIND_LABELS[kind], 'rows': len(rows)})
    if not {'by_name', 'by_location', 'holdings'} & set(by_kind):
        raise ImportError_(
            'Add "Horses by name", "Horses by location" or "Owner holdings". '
            'The keep history files alone do not say which horses are in the yard now.'
        )

    horses = _Horses()
    notes = []

    # 1. Horses by name: the list of current horses, their owner and keep.
    for row in by_kind.get('by_name', []):
        cell = parse_horse_cell(row.get('horsename', ''))
        if not tidy_horse_name(cell['raw_name'])[0]:
            continue
        owner, owner_since = split_since(row.get('currentownership', ''))
        horse = horses.add(cell['raw_name'])
        _describe(horse, cell)
        _breed(horse, cell['breeding'])
        if owner_name(owner):
            horse['owners'] = [[owner_name(owner), '']]
        horse['owner_since'] = _iso(owner_since)
        keep_text, keep_since = split_since(row.get('currentkeepstatus', ''))
        if keep_text:
            horse['keep'] = parse_keep(keep_text)
            horse['keep_since'] = _iso(keep_since)
        horse['sources'].append('by_name')

    first_list = bool(horses.items)

    # 2. Owner holdings: the owners and their shares.
    current_owner = ''
    holdings = {}
    for row in by_kind.get('holdings', []):
        if row.get('ownername', '').strip():
            current_owner = owner_name(row['ownername'])
        raw_name = _spaces(row.get('horsename', ''))
        if not raw_name or not current_owner:
            continue
        description = _spaces(row.get('sexcolour', '')).lower()
        if first_list:
            horse = horses.find(raw_name, current_owner)
        else:
            # The same name under two owners: one horse with two owners when
            # the age, colour and sex are the same, else two horses.
            horse = next((h for h in horses.by_name.get(horse_key(raw_name), [])
                          if h.get('holdings_description') == description), None)
        if horse is None and first_list:
            if not horses.by_name.get(horse_key(raw_name)):
                notes.append(f'"{raw_name}" is in "Owner holdings" but not in "Horses by name": it is left out.')
            continue
        if horse is None:
            horse = horses.add(raw_name)
            horse['holdings_description'] = description
        _describe(horse, parse_description(row.get('sexcolour', '')))
        holdings.setdefault(id(horse), (horse, []))[1].append([current_owner, _spaces(row.get('owned', ''))])
        if 'holdings' not in horse['sources']:
            horse['sources'].append('holdings')
    for horse, owners in holdings.values():
        horse['owners'] = owners

    # 3. Horses by location: the field of each horse.
    for row in by_kind.get('by_location', []):
        raw_name = _spaces(row.get('horse', ''))
        if not raw_name:
            continue
        owners = owner_name(row.get('owners', ''))
        adds = not (first_list or holdings)
        horse = horses.find(raw_name, owners, strict=adds)
        if horse is None:
            if not adds:
                if not horses.by_name.get(horse_key(raw_name)):
                    notes.append(f'"{raw_name}" is in "Horses by location" only: it is left out.')
                continue
            horse = horses.add(raw_name)
            if owners:
                horse['owners'] = [[owners, '']]
        horse['location'] = _spaces(row.get('location', ''))
        horse['location_since'] = _iso(parse_date(row.get('sincedate', '')))
        horse['box'] = _spaces(row.get('box', ''))[:20]
        _describe(horse, parse_description(row.get('description', '')))
        _breed(horse, row.get('breeding', ''))
        horse['sources'].append('by_location')

    # 4. Keep history: the note, and the keep when "Horses by name" is not here.
    gone = {}  # key → a horse that has gone: {'name', 'has_passport', 'owner', 'history', 'last'}
    current = gone_now = None

    def gone_horse(raw_name):
        key = horse_key(raw_name)
        if key not in gone:
            name, has_passport = tidy_horse_name(_spaces(raw_name))
            gone[key] = {'name': name[:100], 'has_passport': has_passport, 'owner': '',
                         'history': [], 'last': ''}
        return gone[key]

    def gone_line(entry, line, *days):
        entry['history'].append(line)
        for day in days:
            day = _iso(parse_date(day))
            if day and day > entry['last']:
                entry['last'] = day

    for row in by_kind.get('keep_history', []):
        dates = _spaces(row.get('keepdates', ''))
        keep = _spaces(row.get('keep', ''))
        comment = _spaces(row.get('comments', ''))
        if row.get('horse', '').strip():
            current = horses.find(_spaces(row['horse']))
            gone_now = None
            if current is None and not horses.by_name.get(horse_key(row['horse'])):
                gone_now = gone_horse(row['horse'])
        if gone_now is not None:
            gone_line(gone_now, f'{dates}: {keep}' + (f'. {comment}' if comment else ''),
                      *dates.lower().replace('since', '').split(' to '))
        if current is None:
            continue
        current['history'].append(f'{dates}: {keep}' + (f'. {comment}' if comment else ''))
        if current['keep'] is None and dates.lower().startswith('since'):
            current['keep'] = parse_keep(keep)
            current['keep_since'] = _iso(parse_date(dates[5:]))

    # 5. Keep history by invoice period: the note of a horse with no keep
    #    history, "InvoiceHorse: No", and the horses that have gone.
    with_history = {id(h) for h in horses.items if h['history']}
    current = gone_now = None
    gone_from_history = False
    billed_until = None
    for row in by_kind.get('invoice_period', []):
        # "01/11/25 : 31/12/26": the period that Yardman's invoices cover.
        _first, _colon, last_day = row.get('keepratesfrom', '').partition(':')
        last_day = parse_date(last_day)
        if last_day and (billed_until is None or last_day > billed_until):
            billed_until = last_day
        owner = owner_name(row.get('owner', ''))
        start, end = _spaces(row.get('from', '')), _spaces(row.get('to', ''))
        line = f'{start} to {end}' if end else f'From {start}'
        line += f': {_spaces(row.get("keepstatus", ""))}'
        if owner:
            line += f' ({owner})'
        if row.get('horse', '').strip():
            current = horses.find(_spaces(row['horse']), owner)
            gone_now = None
            if current is None and not horses.by_name.get(horse_key(row['horse'])):
                gone_now = gone_horse(row['horse'])
                gone_from_history = bool(gone_now['history'])
            if current is not None and row.get('invoicehorse', '').strip().lower() == 'no':
                current['not_invoiced'] = True
        if gone_now is not None:
            if owner and not gone_now['owner']:
                gone_now['owner'] = owner
            if not gone_from_history:
                gone_line(gone_now, line, start, end, row.get('departuredate', ''))
        if current is None or id(current) in with_history:
            continue
        current['history'].append(line)

    if gone:
        notes.append(f'{len(gone)} horses in the keep history are not in the yard now (they have gone).')
    gone_horses = [entry for entry in gone.values() if entry['name']]
    return {'files': names, 'horses': horses.items, 'notes': notes, 'gone': len(gone_horses),
            'gone_horses': gone_horses,
            'billed_until': _iso(billed_until)}


def default_billed_from(data, today=None):
    """The first day that Cgate bills: the day after the period of Yardman's
    invoice report, else the first day of next month."""
    until = parse_date(data.get('billed_until', ''))
    if until:
        return until + timedelta(days=1)
    today = today or timezone.localdate()
    return (today.replace(day=1) + timedelta(days=32)).replace(day=1)


# ---------------------------------------------------------------------------
# build: the plan (reads the yard, writes nothing)
# ---------------------------------------------------------------------------

@dataclass
class HorsePlan:
    data: dict
    status: str = 'new'            # new, in_yard, left_out
    owners: list = field(default_factory=list)   # [(owner key, percentage, primary)]
    location: tuple | None = None  # (site, field)
    rate: tuple | None = None      # (name, rate text)
    start: date | None = None
    leaves: bool = False           # "Away (temp)" with AWAY_LEFT: no stay
    problems: list = field(default_factory=list)
    note: str = ''
    owner_labels: list = field(default_factory=list)
    existing: object = None        # the horse in the yard (status in_yard or update)
    changes: list = field(default_factory=list)  # status update: [(what, was, now)]
    move: dict = field(default_factory=dict)     # status update: what save() changes

    @property
    def name(self):
        return self.data['name']


@dataclass
class Plan:
    horses: list
    owners: dict        # key → {'name', 'existing' (Owner or None)}
    locations: dict     # raw → {'site', 'name', 'existing'}
    rates: dict         # (name lower, rate) → {'name', 'rate', 'existing'}
    notes: list
    away: str
    billed_from: date | None = None
    billed_until: date | None = None   # the end of Yardman's invoice report
    updates_wanted: bool = True        # horses in the yard get Yardman's changes
    gone: list = field(default_factory=list)   # horses that have gone: {'name', 'owner_key', 'history', 'last', ...}
    gone_wanted: bool = False          # they are added as past horses

    def count(self, status):
        return sum(1 for h in self.horses if h.status == status)

    @property
    def new_horses(self):
        return [h for h in self.horses if h.status == 'new']

    @property
    def updates(self):
        return [h for h in self.horses if h.status == 'update']

    @property
    def placed(self):
        """The horses whose stay uses a location and a rate: new, or changed."""
        return self.new_horses + self.updates

    @property
    def counts(self):
        used_owners = {key for h in self.new_horses for key, _p, _m in h.owners}
        used_owners |= {h.move['owner'] for h in self.updates if h.move.get('owner')}
        if self.gone_wanted:
            used_owners |= {g['owner_key'] for g in self.gone if g['owner_key']}
        used_locations = {h.location for h in self.new_horses if h.location}
        used_locations |= {h.move['location'] for h in self.updates if h.move.get('location')}
        used_rates = {h.rate for h in self.new_horses if h.rate}
        used_rates |= {h.move['rate'] for h in self.updates if h.move.get('rate')}
        return {
            'horses': self.count('new'),
            'in_yard': self.count('in_yard'),
            'left_out': self.count('left_out'),
            'owners': sum(1 for k in used_owners if self.owners[k]['existing'] is None),
            'owners_in_yard': sum(1 for k in used_owners if self.owners[k]['existing'] is not None),
            'locations': sum(1 for loc in self._locations_by_pair().values()
                             if loc['existing'] is None and (loc['site'], loc['name']) in used_locations),
            'rates': sum(1 for key, rate in self.rates.items()
                         if rate['existing'] is None and (rate['name'], rate['rate']) in used_rates),
            'stays': sum(1 for h in self.new_horses if not h.leaves),
            'left': sum(1 for h in self.new_horses if h.leaves),
            'updates': self.count('update'),
            'gone': len(self.gone) if self.gone_wanted else 0,
            'gone_found': len(self.gone),
            'added': self.count('new') + (len(self.gone) if self.gone_wanted else 0),
            'problems': sum(1 for h in self.horses if h.problems),
        }

    @property
    def has_changes(self):
        """Horses in the yard that Yardman shows with another owner, location or rate."""
        return any(h.changes for h in self.horses)

    def _locations_by_pair(self):
        return {(loc['site'], loc['name']): loc for loc in self.locations.values()}

    @property
    def location_rows(self):
        """Each location the new horses use, once, for the check page."""
        used = {}
        for horse in self.placed:
            if horse.location:
                used.setdefault(horse.location, 0)
                used[horse.location] += 1
        rows = []
        for raw, loc in sorted(self.locations.items(), key=lambda item: (item[1]['site'], item[1]['name'])):
            pair = (loc['site'], loc['name'])
            if pair in used and pair not in [r['pair'] for r in rows]:
                rows.append({'raw': raw, 'pair': pair, 'site': loc['site'], 'name': loc['name'],
                             'existing': loc['existing'], 'horses': used[pair]})
        return rows

    @property
    def rate_rows(self):
        used = {}
        for horse in self.placed:
            if horse.rate:
                used[horse.rate] = used.get(horse.rate, 0) + 1
        rows = []
        for key, rate in sorted(self.rates.items(), key=lambda item: (item[1]['name'].lower(), item[1]['rate'])):
            pair = (rate['name'], rate['rate'])
            if pair in used:
                rows.append({'key': '|'.join(key), 'pair': pair, 'name': rate['name'], 'rate': rate['rate'],
                             'existing': rate['existing'], 'horses': used[pair]})
        # Rates with one name and other prices: the person can merge one
        # into another. Each horse keeps its price until then.
        for row in rows:
            row['merge_into'] = [{'value': f'{other["name"]}|{other["rate"]}', 'rate': other['rate'],
                                  'horses': other['horses']}
                                 for other in rows
                                 if other['pair'] != row['pair'] and other['name'].lower() == row['name'].lower()]
        return rows

    @property
    def same_name_rates(self):
        """[(name, [(price, horses)])] for each rate name with two or more prices."""
        groups = {}
        for row in self.rate_rows:
            group = groups.setdefault(row['name'].lower(), [])
            if all(other['pair'] != row['pair'] for other in group):
                group.append(row)
        return [(rows[0]['name'], [(row['rate'], row['horses']) for row in rows])
                for rows in groups.values() if len(rows) > 1]


def _owner_in_yard(name, owners_by_key, owners_by_name):
    found = owners_by_name.get(name.lower())
    if found is None:
        matches = owners_by_key.get(owner_key(name), [])
        found = matches[0] if len(matches) == 1 else None
    return found


def _shares(owners):
    """[(name, percentage, primary)] from [[name, share text]]: the shares add
    up to 100, and the largest share is the primary contact."""
    named = []
    for name, share in owners:
        if not name or any(owner_key(name) == owner_key(other) for other, _p in named):
            continue
        try:
            percentage = Decimal(str(share).replace('%', '').strip() or '0')
        except InvalidOperation:
            percentage = Decimal('0')
        named.append((name, percentage))
    if not named:
        return [], []
    problems = []
    total = sum(p for _name, p in named)
    if len(named) == 1:
        named = [(named[0][0], Decimal('100.00'))]
    elif total <= 0 or total > 100 or any(p <= 0 for _name, p in named):
        problems.append('The shares do not add up to 100%. Each owner gets an equal share.')
        each = (Decimal('100') / len(named)).quantize(Decimal('0.01'))
        named = [(name, each) for name, _p in named]
    top = max(range(len(named)), key=lambda i: named[i][1])
    return [(name, pct.quantize(Decimal('0.01')), i == top) for i, (name, pct) in enumerate(named)], problems


def _changes(plan, horse, owners, today, wanted):
    """A horse in the yard: what Yardman says now that Cgate does not have.

    Its location, its rate and (for a horse with one owner) its owner. All
    of them change in one move, from the latest date that Yardman gives
    for them: a stay can only start after the stay it closes.
    """
    existing = plan.existing
    stays = getattr(existing, 'open_stays', [])
    stay = stays[0] if stays else None
    plan.problems = []
    unknown_location = is_unspecified(horse['location'])
    changes, move, dates = [], {}, []
    if stay is None:
        changes.append(('Stay', 'none (left the yard)', f'{plan.location[0]}, {plan.location[1]}'))
        move.update(location=plan.location, rate=plan.rate)
        dates.append(plan.start)
    else:
        if not unknown_location and (stay.location.site.lower(), stay.location.name.lower()) != (
                plan.location[0].lower(), plan.location[1].lower()):
            changes.append(('Location', f'{stay.location.site}, {stay.location.name}',
                            f'{plan.location[0]}, {plan.location[1]}'))
            move['location'] = plan.location
            dates.append(parse_date(horse.get('location_since')))
        if (stay.rate_type.name.lower(), str(stay.rate_type.daily_rate)) != (plan.rate[0].lower(), plan.rate[1]):
            changes.append(('Rate', f'{stay.rate_type.name} £{stay.rate_type.daily_rate}',
                            f'{plan.rate[0]} £{plan.rate[1]}'))
            move['rate'] = plan.rate
            dates.append(parse_date(horse.get('keep_since')))
        shares = list(existing.ownership_shares.all())
        primary = next((key for key, _pct, is_primary in plan.owners if is_primary), None)
        if (primary and len(shares) <= 1 and len(plan.owners) == 1
                and owners[primary]['name'] != NOT_KNOWN_OWNER
                and owner_key(stay.owner.name) != primary):
            changes.append(('Owner', stay.owner.name, owners[primary]['name']))
            move['owner'] = primary
            dates.append(parse_date(horse.get('owner_since')))
    if not changes:
        return
    plan.changes = changes
    if not wanted:
        plan.note = 'Already in the yard: changes in Yardman are left out.'
        return
    dates = [d for d in dates if d]
    day = max(dates) if dates else today
    if stay is not None and day <= stay.start_date:
        day = stay.start_date + timedelta(days=1)
    if day > today:
        plan.note = 'Already in the yard. Yardman has changes, but from a date after today: left out.'
        return
    plan.status, plan.move = 'update', {**move, 'day': day}
    plan.note = f'Updated from {day:%d/%m/%Y}: ' + '; '.join(f'{what} {was} → {now}' for what, was, now in changes)


def build(data, corrections=None):
    """The plan for the files' data and the person's corrections."""
    from .models import Horse, Location, Owner, RateType

    corrections = corrections or {}
    away = corrections.get('away', AWAY_STAY)
    today = timezone.localdate()

    # The yard as it is now.
    owners_by_name, owners_by_key = {}, {}
    for owner in Owner.objects.all():
        owners_by_name.setdefault(owner.name.lower(), owner)
        owners_by_key.setdefault(owner_key(owner.name), []).append(owner)
    matched = set()  # pks of horses in the yard that a horse in the file is
    horses_in_yard = {}
    from django.db.models import Prefetch

    from .models import Placement
    open_stays = Prefetch('placements', to_attr='open_stays', queryset=Placement.objects.filter(
        end_date__isnull=True).select_related('location', 'rate_type', 'owner'))
    for horse in Horse.objects.prefetch_related('ownership_shares__owner', open_stays):
        horses_in_yard.setdefault(horse.name.lower(), []).append(horse)
    locations_in_yard = {
        (loc.site.lower(), loc.name.lower()): loc
        # The last one written wins: a location in use, the oldest first.
        for loc in Location.objects.order_by('-is_archived', '-pk')
    }
    rates_in_yard = {}
    for rate in RateType.objects.order_by('-is_active', '-pk'):
        rates_in_yard[(rate.name.lower(), str(rate.daily_rate))] = rate

    # Locations: split, then the person's corrections.
    raw_locations = {h['location'] for h in data['horses'] if not is_unspecified(h['location'])}
    split = split_locations(raw_locations)
    fixed = corrections.get('locations', {})
    locations = {}
    for raw, (site, place) in split.items():
        site, place = fixed.get(raw, (site, place))
        site, place = _spaces(site)[:100] or NOT_KNOWN_SITE, _spaces(place)[:200] or _spaces(site)[:200]
        locations[raw] = {'site': site, 'name': place,
                          'existing': locations_in_yard.get((site.lower(), place.lower()))}
    unknown_location = (NOT_KNOWN_SITE, NOT_KNOWN_LOCATION)
    locations[''] = {'site': unknown_location[0], 'name': unknown_location[1],
                     'existing': locations_in_yard.get((unknown_location[0].lower(), unknown_location[1].lower()))}

    # Rates, with the person's corrections.
    fixed_rates = corrections.get('rates', {})
    rates = {}

    def rate_for(keep):
        if keep is None:
            name, value = NOT_KNOWN_RATE, '0.00'
        else:
            name, value = keep['name'], keep['rate'] or '0.00'
        key = (name.lower(), value)
        if key not in rates:
            new_name, new_value = fixed_rates.get('|'.join(key), (name, value))
            new_name = _spaces(new_name)[:100] or name
            try:
                new_value = str(Decimal(new_value).quantize(Decimal('0.01')))
            except InvalidOperation:
                new_value = value
            rates[key] = {'name': new_name, 'rate': new_value,
                          'existing': rates_in_yard.get((new_name.lower(), new_value))}
        return rates[key]

    owners = {}

    def owner_entry(name):
        key = owner_key(name) or name.lower()
        if key not in owners:
            owners[key] = {'name': name, 'existing': _owner_in_yard(name, owners_by_key, owners_by_name)}
        return key

    names_in_file = {}
    for horse in data['horses']:
        names_in_file[horse['name'].lower()] = names_in_file.get(horse['name'].lower(), 0) + 1

    plans = []
    for horse in data['horses']:
        plan = HorsePlan(horse)
        plans.append(plan)
        keep = horse.get('keep')
        if not horse['name']:
            plan.status, plan.note = 'left_out', 'No name.'
            continue
        if keep and keep.get('gone'):
            plan.status, plan.note = 'left_out', 'Gone in Yardman.'
            continue

        shares, problems = _shares(horse['owners'])
        plan.problems.extend(problems)
        if not shares:
            shares = [(NOT_KNOWN_OWNER, Decimal('100.00'), True)]
            plan.problems.append(f'No owner in Yardman. It gets the owner "{NOT_KNOWN_OWNER}".')
        plan.owners = [(owner_entry(name), pct, primary) for name, pct, primary in shares]
        plan.owner_labels = [name + (f' ({pct}%)' if len(shares) > 1 else '') for name, pct, _p in shares]

        # In the yard already: the same name, and the same owner when the
        # file or the yard has two horses with that name.
        # One horse in the yard is the match of one horse in the file only.
        same = [h for h in horses_in_yard.get(horse['name'].lower(), []) if h.pk not in matched]
        if same:
            file_owner_keys = {key for key, _p, _m in plan.owners}
            by_owner = [h for h in same
                        if {owner_key(s.owner.name) for s in h.ownership_shares.all()} & file_owner_keys]
            if by_owner or (len(same) == 1 and names_in_file[horse['name'].lower()] == 1):
                plan.status, plan.note = 'in_yard', 'Already in the yard: no change.'
                # Two with the same name and owner ("Luz" and "Luz - no
                # passport"): the passport tells them apart.
                candidates = by_owner or same
                passport = horse.get('has_passport', True)
                plan.existing = next((h for h in candidates if h.has_passport == passport), candidates[0])
                matched.add(plan.existing.pk)
                if keep is None or keep.get('gone'):
                    plan.problems = []
                    continue

        if keep is None:
            plan.problems.append(f'No keep in Yardman. The stay gets the rate "{NOT_KNOWN_RATE}" at £0.00.')
        elif not keep['away'] and not keep['rate']:
            plan.problems.append(f'No daily rate in "{keep["name"]}". It is £0.00: correct it below.')
        if keep and keep['away'] and away == AWAY_LEFT:
            if plan.existing is not None:
                plan.problems = []
                continue
            plan.leaves = True
            continue
        rate = rate_for(keep)
        plan.rate = (rate['name'], rate['rate'])

        location = locations['' if is_unspecified(horse['location']) else horse['location']]
        if is_unspecified(horse['location']):
            plan.problems.append(f'No location in Yardman. It goes to "{NOT_KNOWN_LOCATION}": move it after the import.')
        plan.location = (location['site'], location['name'])

        dates = [parse_date(horse.get(k)) for k in ('keep_since', 'location_since', 'owner_since')]
        dates = [d for d in dates if d]
        start = max(dates) if dates else None
        if start is None:
            start = today
            plan.problems.append('No date in Yardman. The stay starts today.')
        elif start > today:
            plan.problems.append(f'The date {start:%d/%m/%Y} is in the future. The stay starts today.')
            start = today
        plan.start = start
        if horse.get('not_invoiced'):
            plan.problems.append('Yardman does not invoice this horse ("InvoiceHorse: No"). Check its rate.')
        if plan.existing is not None:
            _changes(plan, horse, owners, today, corrections.get('updates', True))

    # Horses that have gone (in the keep history only): past horses, if the
    # person asks for them. A name in the yard already is left out.
    gone_wanted = bool(corrections.get('gone'))
    gone = []
    for entry in data.get('gone_horses', []):
        if horses_in_yard.get(entry['name'].lower()):
            continue
        owner = owner_entry(entry['owner']) if entry['owner'] else None
        gone.append({**entry, 'owner_key': owner})

    used_locations = {h.location for h in plans if h.status in ('new', 'update') and h.location}
    locations = {raw: loc for raw, loc in locations.items()
                 if raw or (loc['site'], loc['name']) in used_locations}
    billed_from = parse_date(corrections.get('billed_from', '')) or default_billed_from(data)
    return Plan(plans, owners, locations, rates, list(data.get('notes', [])), away, billed_from,
                parse_date(data.get('billed_until', '')), corrections.get('updates', True),
                gone, gone_wanted)


# ---------------------------------------------------------------------------
# save and undo
# ---------------------------------------------------------------------------

def history_note(horse):
    lines = [line for line in horse.get('history', []) if line.strip()]
    if not lines:
        return ''
    text = 'Keep history from Yardman:\n' + '\n'.join(lines)
    if len(text) > NOTE_LIMIT:
        text = text[:NOTE_LIMIT - 2].rsplit('\n', 1)[0] + '\n…'
    return text


# An import with this many horses (added and updated) runs in the
# background: about 4 s for 300 horses here, more on a busy server, and a
# request stops after 60 s.
BACKGROUND_FROM = 400


def audit_detail(batch):
    counts = batch.counts
    return (f'{counts.get("horses", 0)} horses, {counts.get("owners", 0)} owners, '
            f'{counts.get("placements", 0)} stays, {counts.get("updates", 0)} horses updated '
            f'from {batch.file_names}')[:500]


def runs_in_background(plan):
    counts = plan.counts
    return counts['added'] + counts['updates'] >= BACKGROUND_FROM


@transaction.atomic
def save(batch, *, user):
    """Make the plan of a checked batch. Returns the plan."""
    from .models import Horse, HorseNote, Location, Owner, OwnershipShare, Placement, RateType

    plan = build(batch.data, batch.corrections)
    made = {'owners': [], 'horses': [], 'locations': [], 'rate_types': [], 'shares': [],
            'placements': [], 'notes': [], 'to_check': [],
            'moves': []}  # [new stay, the stay it closed or None, the share's owner before]

    owner_rows, location_rows, rate_rows = {}, {}, {}

    def owner_for(key):
        if key not in owner_rows:
            entry = plan.owners[key]
            owner = entry['existing']
            if owner is None:
                owner = Owner.objects.create(name=entry['name'])
                made['owners'].append(owner.pk)
            owner_rows[key] = owner
        return owner_rows[key]

    def location_for(pair):
        if pair not in location_rows:
            existing = next((loc['existing'] for loc in plan.locations.values()
                             if (loc['site'], loc['name']) == pair and loc['existing'] is not None), None)
            if existing is None:
                kind = (Location.LocationType.BARN if re.search(r'\b(barn|stables?)\b', pair[1], re.IGNORECASE)
                        else Location.LocationType.FIELD)
                existing = Location.objects.create(site=pair[0], name=pair[1], location_type=kind)
                made['locations'].append(existing.pk)
            location_rows[pair] = existing
        return location_rows[pair]

    def rate_for(pair):
        if pair not in rate_rows:
            existing = next((rate['existing'] for rate in plan.rates.values()
                             if (rate['name'], rate['rate']) == pair and rate['existing'] is not None), None)
            if existing is None:
                existing = RateType.objects.create(name=pair[0], daily_rate=Decimal(pair[1]))
                made['rate_types'].append(existing.pk)
            rate_rows[pair] = existing
        return rate_rows[pair]

    for item in plan.new_horses:
        data = item.data
        notes = []
        if data.get('box'):
            notes.append(f'Box in Yardman: {data["box"]}')
        horse = Horse.objects.create(
            name=item.name,
            age=data.get('age'),
            color=data.get('color') or '',
            sex=data.get('sex') or '',
            breeding=data.get('breeding') or '',
            sire_name=data.get('sire') or '',
            dam_name=data.get('dam') or '',
            has_passport=data.get('has_passport', True),
            is_active=not item.leaves,
        )
        made['horses'].append(horse.pk)
        if item.problems:
            # What to check after the import (the dashboard card, core/switching.py).
            made['to_check'].append([horse.pk, item.problems])
        primary_owner = None
        for key, percentage, primary in item.owners:
            owner = owner_for(key)
            share = OwnershipShare(horse=horse, owner=owner, share_percentage=percentage,
                                   is_primary_contact=primary)
            share._total_checked_by_formset = True  # _shares() made the total 100
            share.save()
            made['shares'].append(share.pk)
            if primary:
                primary_owner = owner
        if not item.leaves:
            placement = Placement(
                horse=horse, owner=primary_owner, location=location_for(item.location),
                rate_type=rate_for(item.rate), start_date=item.start, notes='\n'.join(notes),
                created_by=user,
            )
            placement.save()
            made['placements'].append(placement.pk)
        text = history_note(data)
        if text:
            note = HorseNote.objects.create(horse=horse, text=text, created_by=user)
            made['notes'].append(note.pk)

    # Horses that have gone: past horses, with no stay.
    for entry in plan.gone if plan.gone_wanted else []:
        horse = Horse.objects.create(name=entry['name'], has_passport=entry.get('has_passport', True),
                                     is_active=False)
        made['horses'].append(horse.pk)
        if entry['owner_key']:
            share = OwnershipShare(horse=horse, owner=owner_for(entry['owner_key']),
                                   share_percentage=Decimal('100.00'), is_primary_contact=True)
            share._total_checked_by_formset = True
            share.save()
            made['shares'].append(share.pk)
        text = history_note(entry)
        if entry.get('last'):
            text = f'Left the yard (Yardman): last date {date.fromisoformat(entry["last"]):%d/%m/%Y}.\n' + text
        if text:
            note = HorseNote.objects.create(horse=horse, text=text[:NOTE_LIMIT], created_by=user)
            made['notes'].append(note.pk)

    # Horses in the yard: what changed in Yardman, as one move each.
    from .services import PlacementService
    for item in plan.updates:
        horse = item.existing
        before = horse.current_placement
        new_stay = PlacementService.move_horse(
            horse,
            new_location=location_for(item.move['location']) if 'location' in item.move else before.location,
            move_date=item.move['day'],
            new_owner=owner_for(item.move['owner']) if 'owner' in item.move else None,
            new_rate_type=rate_for(item.move['rate']) if 'rate' in item.move else None,
            notes='Changed in Yardman',
        )
        share_owner_was = getattr(new_stay, 'share_owner_was', None)
        made['moves'].append([new_stay.pk, before.pk if before else None,
                              getattr(share_owner_was, 'pk', share_owner_was)])

    # Days before this date were billed in Yardman: invoices leave them out.
    from .models import BusinessSettings
    business = BusinessSettings.get_settings()
    made['billed_from_before'] = business.livery_billed_from.isoformat() if business.livery_billed_from else ''
    business.livery_billed_from = plan.billed_from
    business.save(update_fields=['livery_billed_from'])
    made['billed_from'] = plan.billed_from.isoformat() if plan.billed_from else ''

    batch.status = batch.Status.IMPORTED
    batch.imported_at = timezone.now()
    batch.made = made
    batch.counts = {key: len(ids) for key, ids in made.items() if key not in ('to_check', 'billed_from', 'billed_from_before')}
    batch.counts['updates'] = len(made['moves'])
    batch.counts['gone'] = len(plan.gone) if plan.gone_wanted else 0
    batch.data = {}
    batch.corrections = {}
    batch.save()
    return plan


def can_undo(batch, now=None):
    now = now or timezone.now()
    return (batch.status == batch.Status.IMPORTED and batch.imported_at is not None
            and now - batch.imported_at <= timedelta(days=UNDO_DAYS))


# Rows that go with a horse that the import made, and that undo may delete
# with it: they are the horse's own record of the import, not later work.
def _own_rows(batch):
    made = batch.made
    return {
        'core.placement': set(made.get('placements', [])),
        'core.ownershipshare': set(made.get('shares', [])),
        'core.horsenote': set(made.get('notes', [])),
    }


# Rows that the app writes by itself when a stay is saved (the field's
# usage, the stable, the turnout) or a horse is saved (its pedigree record).
# History rows (django-simple-history) are left out too.
_AUTOMATIC = {'core.locationusageperiod', 'core.stablestay', 'core.turnout', 'pedigree.pedigreehorse'}


def _with_later_records(model, ids, own):
    """The ids (of ``ids``) of rows that other rows point at, other than the
    rows that the import made and the rows the app writes by itself.

    One query for each kind of row that can point at ``model``.
    """
    busy = set()
    ids = set(ids)
    if not ids:
        return busy
    for relation in model._meta.related_objects:
        related = relation.related_model
        label = related._meta.label_lower
        if label in _AUTOMATIC or related._meta.model_name.startswith('historical'):
            continue
        if relation.many_to_many:
            through = relation.through
            column = next(f.name for f in through._meta.fields
                          if getattr(f, 'related_model', None) is model)
            rows = through._default_manager.filter(**{f'{column}__in': ids}).values_list(column, flat=True)
            busy.update(rows)
            continue
        if not (relation.one_to_many or relation.one_to_one):
            continue
        rows = related._base_manager.filter(**{f'{relation.field.name}__in': ids})
        mine = own.get(label)
        if mine:
            rows = rows.exclude(pk__in=mine)
        busy.update(rows.values_list(relation.field.name, flat=True).distinct())
    return busy & ids


@transaction.atomic
def undo(batch):
    """Delete what the batch made. Returns (deleted counts, names kept)."""
    from .models import Horse, HorseNote, Location, Owner, OwnershipShare, Placement, RateType

    made, own, kept = batch.made, _own_rows(batch), []
    deleted = {'horses': 0, 'owners': 0, 'locations': 0, 'rate_types': 0, 'moves': 0}
    # The moves of horses that were in the yard: the stay before comes back,
    # as the Undo of a move does it (only if nothing changed since).
    from .services import PlacementService
    for new_id, before_id, share_owner_was in reversed(made.get('moves', [])):
        new_stay = Placement.objects.filter(pk=new_id).first()
        if new_stay is None:
            continue
        if before_id is None:
            # The horse had left the yard: the stay that brought it back goes.
            if new_stay.end_date is None and not new_stay.invoice_items.exists():
                new_stay.delete()
                deleted['moves'] += 1
            else:
                kept.append(f'the stay of {new_stay.horse.name}')
            continue
        restored, failed, _gone = PlacementService.undo_move_group(
            [new_id], destination_id=new_stay.location_id, move_date=new_stay.start_date,
            share_owner_id=share_owner_was)
        deleted['moves'] += len(restored)
        kept.extend(f'the move of {horse.name}' for horse, _reason in failed)
    busy = _with_later_records(Horse, made.get('horses', []), own)
    busy_stays = _with_later_records(Placement, made.get('placements', []), own)
    horse_of_stay = dict(Placement.objects.filter(pk__in=busy_stays).values_list('pk', 'horse_id'))
    busy |= set(horse_of_stay.values())
    for horse in Horse.objects.filter(pk__in=made.get('horses', [])).select_for_update():
        if horse.pk in busy:
            kept.append(horse.name)
            continue
        for placement in Placement.objects.filter(horse=horse, pk__in=made.get('placements', [])):
            placement.delete()  # the model's delete puts the field's usage right
        HorseNote.objects.filter(horse=horse, pk__in=made.get('notes', [])).delete()
        OwnershipShare.objects.filter(horse=horse, pk__in=made.get('shares', [])).delete()
        horse.delete()
        deleted['horses'] += 1
    for owner in Owner.objects.filter(pk__in=made.get('owners', [])):
        if owner.delete_blockers() or owner.ownership_shares.exists() or owner.placements.exists():
            kept.append(owner.name)
            continue
        owner.delete()
        deleted['owners'] += 1
    for location in Location.objects.filter(pk__in=made.get('locations', [])):
        if location.placements.exists():
            kept.append(f'{location.site} {location.name}')
            continue
        location.delete()
        deleted['locations'] += 1
    for rate in RateType.objects.filter(pk__in=made.get('rate_types', [])):
        if rate.placements.exists():
            kept.append(rate.name)
            continue
        rate.delete()
        deleted['rate_types'] += 1
    # The billing date goes back to what it was, unless someone changed it since.
    from .models import BusinessSettings
    business = BusinessSettings.get_settings()
    if 'billed_from' in made and (business.livery_billed_from.isoformat()
                                  if business.livery_billed_from else '') == made['billed_from']:
        business.livery_billed_from = parse_date(made.get('billed_from_before', ''))
        business.save(update_fields=['livery_billed_from'])
    batch.status = batch.Status.UNDONE
    batch.undone_at = timezone.now()
    batch.save(update_fields=['status', 'undone_at'])
    return deleted, kept
