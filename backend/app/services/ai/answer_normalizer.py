"""Use a small model to transcribe bounded educational numerical language."""
import re
from difflib import get_close_matches

from ...learning.numeric_format import UNITS, clean_numeric_text, target_unit
from .context_builder import _safe_number
from .schemas import NormalizedNumber
from .service import invoke_task, is_enabled


NUMBER_WORDS = set('''zero un unu una o doi doua trei patru cinci sase sapte opt noua zece
    unsprezece doisprezece douasprezece treisprezece paisprezece patrusprezece cincisprezece
    saisprezece saptesprezece optsprezece nouasprezece douazeci treizeci patruzeci cincizeci
    saizeci saptezeci optzeci nouazeci suta sute mie mii milion milioane miliard miliarde
    jumatate jumatati treime treimi sfert sferturi cincime cincimi sesime sesimi septime
    optime optimi nouime nouimi zecime zecimi sutime sutimi miime miimi supra pe peste
    virgula intreg intregi plus minus si de'''.split())
TOKEN = re.compile(r'\d+(?:[.,]\d+)?|[a-z]+[²³23]?|[/+\-]')


def _educational_answer(question, answer, target):
    text = clean_numeric_text(answer)
    if not text:
        return None
    tokens = TOKEN.findall(text)
    if ''.join(tokens) != re.sub(r'\s+', '', text) or len(tokens) > 24:
        return None
    vocabulary = NUMBER_WORDS | UNITS.keys() | ({target} if target else set())
    safe = []
    for token in tokens:
        if token[0].isdigit():
            if _safe_number(question, token) is None:
                return None
        elif token not in ('/', '+', '-') and token not in vocabulary:
            matches = get_close_matches(token, vocabulary, n=2, cutoff=0.8) if len(token) >= 4 else []
            if len(matches) != 1:
                return None
            token = matches[0]
        if token in UNITS and (target not in UNITS or UNITS[token][0] != UNITS[target][0]):
            return None
        safe.append(token)
    return ' '.join(safe) if any(token in vocabulary for token in safe) else None


def normalize_number(question, answer, settings, usage_tracker):
    if not is_enabled(settings) or not settings.get('api_key') or not settings.get('model'):
        return None
    target = target_unit(question)
    safe_answer = _educational_answer(question, answer, target)
    if safe_answer is None:
        return None
    # Keep the correct answer and the problem's numerical data outside this request.
    payload = {'answer': safe_answer, 'target_unit': target, 'answer_type': question['answer_type']}
    response, _ = invoke_task('normalize_number', payload, NormalizedNumber,
                              {**settings, 'max_output_tokens': min(256, settings.get('max_output_tokens', 256)),
                               'max_retries': 0}, usage_tracker)
    if response and response.value and re.fullmatch(r'[+-]?\d+(?:[.,/]\d+)?', response.value):
        return response.value
    return None
