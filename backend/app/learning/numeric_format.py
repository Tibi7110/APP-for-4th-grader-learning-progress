"""Interpret common written numerical answers using exact unit conversions."""
import re
import unicodedata
from fractions import Fraction


# Each unit has a dimension and a factor in that dimension's base unit.
UNITS = {}
for dimension, factor, aliases in (
    ('money', 1, 'ban bani'), ('money', 100, 'leu lei ron'),
    ('length', 1, 'mm milimetru milimetri'), ('length', 10, 'cm centimetru centimetri'),
    ('length', 100, 'dm decimetru decimetri'), ('length', 1000, 'm metru metri'),
    ('length', 1000000, 'km kilometru kilometri'),
    ('mass', 1, 'g gram grame'), ('mass', 1000, 'kg kilogram kilograme'),
    ('mass', 100000, 'chintal chintale'), ('mass', 1000000, 't tona tone'),
    ('capacity', 1, 'ml mililitru mililitri'), ('capacity', 100, 'dl decilitru decilitri'),
    ('capacity', 1000, 'l litru litri'),
    ('time', 1, 'secunda secunde'), ('time', 60, 'min minut minute'),
    ('time', 3600, 'h ora ore'), ('time', 86400, 'zi zile'),
    ('time', 604800, 'saptamana saptamani'),
    ('area', 1, 'cm² cm2'), ('area', 10000, 'm² m2'),
    ('volume', 1, 'cm³ cm3'), ('volume', 1000000, 'm³ m3'),
):
    for alias in aliases.split():
        UNITS[alias] = (dimension, factor)


def fold_text(text):
    return ''.join(char for char in unicodedata.normalize('NFD', text.casefold())
                   if not unicodedata.combining(char))


def target_unit(question):
    statement = fold_text(question.get('question', ''))
    # A count question takes precedence over units mentioned in its data,
    # e.g. "Câte monede de 50 bani" asks for a number of coins.
    last_clause = re.split(r'[.!?]\s+', statement)[-1]
    count = re.search(r'\bcat[ei]\s+([a-z]+[²³23]?)\b(?![²³])', last_clause)
    if count:
        return count.group(1)
    for unit in reversed(re.findall(r'\bin\s+([a-z]+[²³23]?)', last_clause)):
        if unit in UNITS:
            return unit
    if re.search(r'\bcat\s+costa\b', last_clause) and re.search(r'\blei\b', statement):
        return 'lei'
    return None


def clean_numeric_text(answer):
    if not isinstance(answer, str) or len(answer) > 160:
        return None
    text = ' '.join(fold_text(answer).strip().split()).rstrip('.!')
    return re.sub(r'^(?:(?:raspuns(?:ul)?|rezultat(?:ul)?|rest(?:ul)?|r)\s*(?:este|:|=)\s*|am obtinut\s+|este\s+)', '', text)


_AMOUNT = r'[+-]?(?:\d{1,3}(?: \d{3})+|\d+)(?:[.,]\d+)?'
_QUANTITY = rf'({_AMOUNT})\s*(?:de\s+)?([a-z]+[²³23]?)'


def _quantity_value(value):
    return Fraction(value.replace(' ', '').replace(',', '.'))


def formatted_number(question, answer):
    text = clean_numeric_text(answer)
    if not text:
        return None
    if re.fullmatch(_AMOUNT, text):
        return _quantity_value(text)
    match = re.fullmatch(_QUANTITY + r'(?:(?:\s+(?:si\s+)?|,\s*)' + _QUANTITY + r')?', text)
    if not match:
        return None
    pairs = [(value, unit) for value, unit in (match.groups()[:2], match.groups()[2:]) if value is not None]
    target = target_unit(question)
    if target not in UNITS:
        if len(pairs) == 1 and target and pairs[0][1] == target:
            return _quantity_value(pairs[0][0])
        return None
    dimension, factor = UNITS[target]
    if any(unit not in UNITS or UNITS[unit][0] != dimension for _, unit in pairs):
        return None
    return sum(_quantity_value(value) * UNITS[unit][1] for value, unit in pairs) / factor
