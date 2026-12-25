"""Exact arithmetic with a small grammar. No eval, ast execution or imports."""
import re
from fractions import Fraction


class MathSyntaxError(ValueError):
    pass


_TOKEN = re.compile(r"\d+(?:[.,]\d{1,4})?|[()+*/:\-×÷−]")
_BOUND = 1_000_000_000


def evaluate_expression(expression: str) -> Fraction:
    if not isinstance(expression, str) or not expression.strip() or len(expression) > 160:
        raise MathSyntaxError("Expresie invalidă.")
    normalized = expression.replace(" ", "").replace("\t", "").replace("−", "-")
    tokens = _TOKEN.findall(normalized)
    if "".join(tokens) != normalized or len(tokens) > 60:
        raise MathSyntaxError("Expresia conține simboluri nepermise.")
    position = 0

    def bounded(value: Fraction) -> Fraction:
        if abs(value) > _BOUND or value.denominator > _BOUND:
            raise MathSyntaxError("Număr în afara limitelor.")
        return value

    def factor() -> Fraction:
        nonlocal position
        if position >= len(tokens):
            raise MathSyntaxError("Lipsește un termen.")
        token = tokens[position]
        position += 1
        if token == "(":
            result = addition()
            if position >= len(tokens) or tokens[position] != ")":
                raise MathSyntaxError("Paranteze incomplete.")
            position += 1
            return result
        if token == "-":
            return bounded(-factor())
        if not token[0].isdigit():
            raise MathSyntaxError("Termen necunoscut.")
        if len(token) > 12:
            raise MathSyntaxError("Număr prea mare.")
        return bounded(Fraction(token.replace(",", ".")))

    def multiplication() -> Fraction:
        nonlocal position
        value = factor()
        while position < len(tokens) and tokens[position] in {"*", "×", "/", ":", "÷"}:
            operator = tokens[position]
            position += 1
            term = factor()
            if operator in {"*", "×"}:
                value = bounded(value * term)
            else:
                if term == 0:
                    raise MathSyntaxError("Împărțire la zero.")
                value = bounded(value / term)
        return value

    def addition() -> Fraction:
        nonlocal position
        value = multiplication()
        while position < len(tokens) and tokens[position] in {"+", "-"}:
            operator = tokens[position]
            position += 1
            term = multiplication()
            value = bounded(value + term if operator == "+" else value - term)
        return value

    try:
        result = addition()
    except (RecursionError, ZeroDivisionError, ValueError) as error:
        raise MathSyntaxError("Expresie invalidă.") from error
    if position != len(tokens):
        raise MathSyntaxError("Expresie incompletă.")
    return result


def numeric_answer(value: object) -> Fraction | None:
    if isinstance(value, bool):
        return None
    text = str(value).strip()
    if not re.fullmatch(r"[+-]?\d{1,7}(?:\s*[/,:.]\s*\d{1,6})?", text):
        return None
    try:
        return evaluate_expression(text.lstrip("+"))
    except MathSyntaxError:
        return None


def verify_reasoning(reasoning: str | None) -> bool | None:
    """Check only explicit arithmetic equalities. Absence of proof is unknown."""
    if not reasoning or not isinstance(reasoning, str) or len(reasoning) > 800:
        return None
    found = False
    for line in re.split(r"[;\n]", reasoning):
        if "=" not in line:
            continue
        chunks = [chunk.strip() for chunk in line.split("=")]
        try:
            values = [evaluate_expression(chunk) for chunk in chunks]
        except MathSyntaxError:
            continue
        found = True
        if len(set(values)) != 1:
            return False
    return True if found else None
