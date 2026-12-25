"""Local answer evaluation. Fractions and expressions use exact arithmetic."""
import ast
import operator
import re
import unicodedata
from fractions import Fraction

from .numeric_format import clean_numeric_text, formatted_number


class InvalidExpression(ValueError):
    pass


def normalize(value):
    if not isinstance(value, str):
        return value
    return ' '.join(unicodedata.normalize('NFC', value).replace('ş', 'ș').replace('ţ', 'ț').replace('Ş', 'Ș').replace('Ţ', 'Ț').strip().split()).casefold()


OPERATORS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}


def exact_expression(value):
    text = str(value).strip().replace('\u00a0', ' ').replace('\u202f', ' ').replace('×', '*').replace('÷', '/').replace(':', '/').replace('−', '-').replace(',', '.')
    text = re.sub(r'(?<![0-9])([0-9]{1,3}(?: [0-9]{3})+)(?![0-9])', lambda m: m.group(0).replace(' ', ''), text)
    if len(text) > 100 or not re.fullmatch(r'[0-9.()+*/\-\s]+', text):
        raise InvalidExpression('Expresie neacceptată')
    def walk(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            result = Fraction(ast.get_source_segment(text, node))
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            result = walk(node.operand) * (-1 if isinstance(node.op, ast.USub) else 1)
        elif isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:
            result = OPERATORS[type(node.op)](walk(node.left), walk(node.right))
        else:
            raise InvalidExpression('Operație neacceptată')
        if abs(result.numerator) > 10**15 or result.denominator > 10**12:
            raise InvalidExpression('Număr prea mare')
        return result
    try:
        return walk(ast.parse(text, mode='eval').body)
    except (SyntaxError, ValueError, ZeroDivisionError, TypeError, RecursionError, OverflowError) as error:
        raise InvalidExpression('Expresie nevalidă') from error


def demonstrably_invalid_reasoning(reasoning):
    # Only assess explicit standalone arithmetic equalities; prose may have many valid methods.
    for line in re.split(r'[;\n]', str(reasoning or '')):
        line = line.strip().rstrip('.')
        if '=' not in line or not re.fullmatch(r'[0-9.,()+*/×÷:−\-\s=]+', line):
            continue
        try:
            values = [exact_expression(part) for part in line.split('=')]
        except InvalidExpression:
            continue
        if len(set(values)) != 1:
            return True
    return False


def canonical(value):
    if isinstance(value, list):
        return [canonical(v) for v in value]
    if isinstance(value, dict):
        return {normalize(str(k)): canonical(v) for k, v in value.items()}
    return normalize(value)


def numeric_submission(question, answer):
    try:
        return exact_expression(answer)
    except InvalidExpression:
        formatted = formatted_number(question, answer)
        return exact_expression(formatted if formatted is not None else clean_numeric_text(answer))


def evaluate(question, answer, reasoning='', *, normalizer=None):
    answer_type = question['answer_type']
    if answer is None or answer == '' or answer == [] or answer == {}:
        return False, False
    accepted = [question.get('answer'), *question.get('accepted_alternatives', [])]
    if answer_type in ('number', 'fraction', 'numeric'):
        try:
            submitted = numeric_submission(question, answer)
        except InvalidExpression:
            formatted = normalizer(question, answer) if normalizer else None
            try:
                submitted = exact_expression(formatted)
            except InvalidExpression:
                return False, False
        correct = False
        for candidate in accepted:
            try:
                if submitted == exact_expression(candidate):
                    correct = True
                    break
            except InvalidExpression:
                continue
    elif answer_type == 'multiple_select':
        correct = isinstance(answer, list) and any(isinstance(c, list) and sorted(map(str, canonical(answer))) == sorted(map(str, canonical(c))) for c in accepted)
    elif answer_type in ('composition', 'reasoning', 'open_ended', 'multi_step'):
        # A written response requires a rubric and educational evaluation.
        return None, False
    else:
        correct = any(c is not None and canonical(answer) == canonical(c) for c in accepted)
        if not correct and answer_type in ('reading', 'grammar') and question.get('rubric'):
            return None, False
    invalid_reasoning = bool(correct and reasoning and question['subject'] == 'math' and demonstrably_invalid_reasoning(reasoning))
    return bool(correct and not invalid_reasoning), invalid_reasoning
