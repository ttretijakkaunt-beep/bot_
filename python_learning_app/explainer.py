"""Пояснения к словам и отдельным символам в примерах кода."""

from __future__ import annotations

import ast
import io
import re
import tokenize


_WORD_EXPLANATIONS = {
    "print": (
        "print — вывод на экран",
        "Встроенная команда Python. Значение в скобках появится в окне «Результат».",
    ),
    "input": (
        "input — чтение ввода",
        "Читает одну строку из поля «Ввод для input()». Результат сначала всегда является текстом.",
    ),
    "int": (
        "int — целое число",
        "Преобразует текст с цифрами в целое число, чтобы с ним можно было считать.",
    ),
    "float": (
        "float — дробное число",
        "Преобразует текст в число, которое может содержать дробную часть, например 2.5.",
    ),
    "sum": (
        "sum — сумма списка",
        "Складывает числа из списка. Например, sum([2, 3]) вернёт 5.",
    ),
    "range": (
        "range — последовательность чисел",
        "Создаёт числа для цикла. Правая граница не включается: range(1, 4) даёт 1, 2, 3.",
    ),
    "def": (
        "def — создание функции",
        "Начинает объявление функции. После имени и скобок ставится двоеточие, а тело функции пишется с отступом.",
    ),
    "return": (
        "return — вернуть результат",
        "Завершает работу функции и передаёт результат обратно туда, откуда её вызвали.",
    ),
    "if": (
        "if — проверка условия",
        "Запускает следующий блок кода только тогда, когда условие истинно.",
    ),
    "else": (
        "else — иначе",
        "Запускает альтернативный блок, если условие после if оказалось ложным.",
    ),
    "for": (
        "for — повторение",
        "Запускает команды внутри блока по одному разу для каждого значения последовательности.",
    ),
    "in": (
        "in — перебор значений",
        "В цикле for связывает переменную со значениями, которые цикл перебирает.",
    ),
}

_OPERATOR_EXPLANATIONS = {
    "=": (
        "= — присваивание",
        "Сохраняет значение справа под именем слева: message = \"Привет\". Это не проверка равенства.",
    ),
    "+": ("+ — сложение", "Складывает числа или соединяет строки — в зависимости от значений."),
    "-": ("- — вычитание", "Вычитает правое число из левого."),
    "*": ("* — умножение", "Умножает левое число на правое."),
    "/": ("/ — деление", "Делит левое число на правое. Результат обычно дробный."),
    ">=": (">= — сравнение", "Проверяет, больше ли левое значение правого или равно ему."),
    "<=": ("<= — сравнение", "Проверяет, меньше ли левое значение правого или равно ему."),
    "==": ("== — проверка равенства", "Сравнивает два значения. В отличие от =, ничего не сохраняет."),
    "!=": ("!= — проверка неравенства", "Проверяет, что два значения различаются."),
    ":": (
        ": — начало блока",
        "После if, else, for или def двоеточие показывает, что дальше пойдут команды этого блока с отступом.",
    ),
    "(": (
        "( — открывающая скобка",
        "После имени функции здесь начинаются передаваемые ей значения. Например, в print(5) значение для вывода — 5.",
    ),
    ")": (
        ") — закрывающая скобка",
        "Закрывает список значений, переданных функции, или выражение, которое было открыто скобкой (.",
    ),
    "[": (
        "[ — начало списка",
        "Квадратная скобка начинает список. Его элементы записываются через запятую: [2, 3, 4].",
    ),
    "]": (
        "] — конец списка",
        "Закрывает список, который начался с [.",
    ),
    ",": (
        ", — разделитель",
        "Отделяет один элемент списка или один аргумент функции от следующего.",
    ),
    "#": (
        "# — комментарий",
        "Всё после # до конца строки — заметка для человека. Python её не выполняет.",
    ),
}


def _line_offsets(source: str) -> list[int]:
    offsets = [0]
    for index, character in enumerate(source):
        if character == "\n":
            offsets.append(index + 1)
    return offsets


def _token_spans(source: str):
    offsets = _line_offsets(source)
    try:
        for token in tokenize.generate_tokens(io.StringIO(source).readline):
            start_line, start_column = token.start
            end_line, end_column = token.end
            start = offsets[start_line - 1] + start_column if start_line <= len(offsets) else len(source)
            end = offsets[end_line - 1] + end_column if end_line <= len(offsets) else len(source)
            yield token, start, end
    except (IndentationError, tokenize.TokenError, SyntaxError):
        return


def _string_explanation(source: str, offset: int, selected: str) -> tuple[str, str] | None:
    for token, start, end in _token_spans(source):
        if token.type != tokenize.STRING or not (start <= offset < end):
            continue

        match = re.match(r"(?i)^([rubf]*)(\"\"\"|'''|\"|')", token.string)
        if not match:
            return None
        prefix = match.group(1)
        quote = match.group(2)
        local_offset = offset - start

        if "f" in prefix.lower() and local_offset < len(prefix):
            return (
                "f — префикс f-строки",
                "Буква f перед кавычками просит Python подставлять значения в фигурных скобках. "
                'Например, f"Привет, {name}!" вставит текущее значение name. Без f Python выведет '
                'символы {name} как обычный текст.',
            )

        quote_start = len(prefix)
        if (
            quote_start <= local_offset < quote_start + len(quote)
            or local_offset >= len(token.string) - len(quote)
        ):
            return (
                "Кавычки — границы текста",
                "Кавычки отмечают границы строки текста и показывают Python, где она начинается и заканчивается. "
                "Сами кавычки обычно не выводятся на экран.",
            )

        content_start = quote_start + len(quote)
        content_end = len(token.string) - len(quote)
        content_offset = local_offset - content_start
        content_before_cursor = token.string[content_start : max(content_start, local_offset)]
        inside_f_expression = (
            "f" in prefix.lower()
            and content_before_cursor.rfind("{") > content_before_cursor.rfind("}")
        )

        if "f" in prefix.lower() and (selected in {"{", "}"} or "{" in selected or "}" in selected):
            return (
                "{ } — место для значения",
                "В f-строке фигурные скобки отмечают выражение, которое Python должен вычислить. "
                "Здесь {name} заменяется значением переменной name.",
            )
        if inside_f_expression:
            return (
                f"{selected.strip() or 'Имя внутри скобок'} — значение переменной",
                "Внутри фигурных скобок f-строки Python ищет значение переменной и вставляет его в текст. "
                "Здесь это не буквальные символы: подставляется содержимое переменной.",
            )
        if local_offset < content_end:
            return (
                "Текст строки",
                "Это обычный текст внутри кавычек. Python выводит его именно так, как он написан "
                "(кроме значений в фигурных скобках f-строки).",
            )
        return None
    return None


def _select_token(source: str, offset: int) -> str:
    if not source:
        return ""
    offset = max(0, min(offset, len(source) - 1))
    character = source[offset]
    if character.isalnum() or character == "_":
        start = offset
        end = offset + 1
        while start > 0 and (source[start - 1].isalnum() or source[start - 1] == "_"):
            start -= 1
        while end < len(source) and (source[end].isalnum() or source[end] == "_"):
            end += 1
        return source[start:end]

    for operator in (">=", "<=", "==", "!=", "**", "//", "+=", "-="):
        if source.startswith(operator, offset):
            return operator
        if offset > 0 and source.startswith(operator, offset - 1):
            return operator
    return character


def explain_code_selection(
    source: str,
    offset: int,
    selection: str = "",
) -> tuple[str, str]:
    """Объясняет выбранное слово или символ в примере.

    ``offset`` — позиция выбранного фрагмента в исходном коде. Если выделения нет,
    объясняется слово или символ под курсором.
    """
    if not source:
        return "Нет примера", "В этом уроке нет фрагмента кода для разбора."

    offset = max(0, min(offset, len(source) - 1))
    selected = selection.strip()
    token = selected if selected else _select_token(source, offset)

    string_meaning = _string_explanation(source, offset, token)
    if string_meaning:
        return string_meaning

    if selected and re.fullmatch(r"[A-Za-z_]\w*", selected):
        containing_word = _select_token(source, offset)
        if (
            containing_word.isidentifier()
            and len(containing_word) > len(selected)
            and selected in containing_word
        ):
            token = containing_word
    elif selected and selected in {">", "<", "=", "!", "/", "*", "+", "-"}:
        containing_operator = _select_token(source, offset)
        if len(containing_operator) > len(selected):
            token = containing_operator

    if token in _WORD_EXPLANATIONS:
        return _WORD_EXPLANATIONS[token]
    if token in _OPERATOR_EXPLANATIONS:
        if token == ":":
            line_start = source.rfind("\n", 0, offset) + 1
            before_colon = source[line_start:offset].strip()
            if before_colon.startswith("if "):
                return _OPERATOR_EXPLANATIONS[token]
            if before_colon.startswith(("for ", "def ", "else")):
                return _OPERATOR_EXPLANATIONS[token]
        return _OPERATOR_EXPLANATIONS[token]

    if token and (token[0].isalpha() or token[0] == "_"):
        try:
            tree = ast.parse(source)
        except SyntaxError:
            tree = None
        if tree is not None:
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef) and node.name == token:
                    return (
                        f"{token} — имя функции",
                        "Это имя задаётся после def. Позже по нему можно вызвать команды внутри функции.",
                    )
                if isinstance(node, ast.Name) and node.id == token:
                    if isinstance(node.ctx, ast.Store):
                        return (
                            f"{token} — имя переменной",
                            "Это имя, которому присваивается значение. Позже можно обратиться к этому имени, "
                            "чтобы использовать сохранённое значение.",
                        )
                    return (
                        f"{token} — использование имени",
                        "Python ищет значение, сохранённое под этим именем. В этом примере это переменная.",
                    )
        return (
            f"{token} — слово в коде",
            "Посмотри, где это имя было объявлено или присвоено: так можно понять, какое значение оно обозначает.",
        )

    if token.isspace():
        return (
            "Пробел или отступ",
            "Отступ в начале строки показывает Python, что команда принадлежит блоку if, циклу или функции.",
        )
    return (
        f"Символ «{token}»",
        "В Python знаки препинания разделяют команды, значения и выражения. Выдели слово рядом, чтобы узнать о нём больше.",
    )
