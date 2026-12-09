"""Учебные задания и проверка решений для курса Python."""

from __future__ import annotations

import ast
import math
import os
import re
import subprocess
import sys
import tempfile
import threading
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Callable


@dataclass(frozen=True)
class RunResult:
    """Результат запуска ученического кода в отдельном процессе."""

    output: str
    returncode: int
    timed_out: bool = False
    output_limited: bool = False


@dataclass(frozen=True)
class CheckResult:
    """Итог проверки упражнения."""

    passed: bool
    message: str
    run_result: RunResult | None = None


ExpectedOutput = Callable[[str], str | None]


@dataclass(frozen=True)
class Lesson:
    id: str
    title: str
    subtitle: str
    concept: str
    task: str
    hint: str
    starter_code: str
    sample_input: str
    expected_for_input: ExpectedOutput
    required_nodes: tuple[str, ...] = ()
    required_calls: tuple[str, ...] = ()
    required_names: tuple[str, ...] = ()
    required_assignments: tuple[str, ...] = ()
    required_operators: tuple[str, ...] = ()
    duration: str = "5 минут"
    semantic_check: str = ""


@dataclass(frozen=True)
class LessonGuide:
    """Подробный разбор с примером, пошаговым объяснением и типичной ошибкой."""

    explanation: str
    example_code: str
    example_input: str
    example_output: str
    steps: tuple[str, ...]
    parts: tuple[tuple[str, str], ...]
    common_mistake: str
    comparison_code: str = ""
    comparison_output: str = ""
    comparison_explanation: str = ""


def _fixed_output(value: str) -> ExpectedOutput:
    return lambda _stdin: value


def _first_line(stdin: str) -> str | None:
    lines = stdin.splitlines()
    return lines[0] if lines else None


def _greeting_output(stdin: str) -> str | None:
    name = _first_line(stdin)
    return None if name is None else f"Привет, {name}!"


def _sum_output(stdin: str) -> str | None:
    parts = stdin.split()
    if len(parts) < 2:
        return None
    try:
        return str(int(parts[0]) + int(parts[1]))
    except ValueError:
        return None


def _age_output(stdin: str) -> str | None:
    line = _first_line(stdin)
    if line is None:
        return None
    try:
        age = int(line)
    except ValueError:
        return None
    return "Доступ разрешён" if age >= 18 else "Пока рано"


def _fahrenheit_output(stdin: str) -> str | None:
    line = _first_line(stdin)
    if line is None:
        return None
    try:
        celsius = float(line)
    except ValueError:
        return None
    if not math.isfinite(celsius):
        return None
    return str(celsius * 9 / 5 + 32)


LESSONS: tuple[Lesson, ...] = (
    Lesson(
        id="first-print",
        title="Привет, Python!",
        subtitle="Запусти свою первую команду и выведи текст на экран.",
        concept=(
            "Команда print(...) показывает результат в окне программы. "
            "Текст нужно заключить в кавычки: одинарные или двойные."
        ),
        task="Выведи в результат ровно эту фразу: «Привет, мир!»",
        hint='Передай текст в print: print("Привет, мир!").',
        starter_code="# Напиши здесь свою первую команду\n",
        sample_input="",
        expected_for_input=_fixed_output("Привет, мир!"),
        required_calls=("print",),
        duration="3 минуты",
    ),
    Lesson(
        id="variables",
        title="Переменные",
        subtitle="Сохрани значение под именем и используй его в коде.",
        concept=(
            "Переменная — это имя для значения. Например, name = \"Аня\" "
            "сохраняет текст, а print(name) выводит его без кавычек."
        ),
        task='Создай переменную message со значением «Аня» и выведи её.',
        hint='Сначала напиши message = "Аня", затем print(message).',
        starter_code="# Создай переменную message\n\n# Выведи её значение\n",
        sample_input="",
        expected_for_input=_fixed_output("Аня"),
        required_calls=("print",),
        required_names=("message",),
        required_assignments=("message",),
        duration="5 минут",
    ),
    Lesson(
        id="input",
        title="Ввод с клавиатуры",
        subtitle="Научи программу отвечать на то, что вводит человек.",
        concept=(
            "input() читает одну строку ввода. Полученное значение можно "
            "сохранить в переменную, а f-строка помогает вставить его в текст."
        ),
        task="Прочитай имя с помощью input() и выведи приветствие вида «Привет, Мира!».",
        hint='Используй name = input(), затем print(f"Привет, {name}!").',
        starter_code="# input() прочитает строку из поля «Ввод» ниже\n\n",
        sample_input="Мира\n",
        expected_for_input=_greeting_output,
        required_calls=("input", "print"),
        duration="5 минут",
    ),
    Lesson(
        id="math",
        title="Числа и вычисления",
        subtitle="Прочитай два числа, сложи их и покажи ответ.",
        concept=(
            "input() возвращает текст, поэтому для вычислений его нужно "
            "превратить в число. int(input()) читает целое число; оператор + складывает."
        ),
        task="Считай два целых числа (по одному на строку), сложи их и выведи сумму.",
        hint="Два раза используй int(input()), затем выведи первое число + второе.",
        starter_code=(
            "# В поле «Ввод» уже есть два числа: 8 и 5\n"
            "# Прочитай их через int(input()), сложи и выведи сумму\n"
        ),
        sample_input="8\n5\n",
        expected_for_input=_sum_output,
        required_calls=("input", "print"),
        required_operators=("Add",),
        duration="6 минут",
    ),
    Lesson(
        id="conditions",
        title="Условия if и else",
        subtitle="Добавь программе выбор: что делать при разных условиях.",
        concept=(
            "Условие if проверяет выражение. Если оно истинно, выполняется один блок; "
            "иначе срабатывает else. В Python блоки обозначаются отступами."
        ),
        task=(
            "Прочитай возраст. Если ему 18 или больше — выведи сообщение, что можно пройти. "
            "Иначе сообщи, что пока нельзя. Формулировки выбери сам — важен смысл."
        ),
        hint="Сравни age >= 18. После if и else поставь двоеточие, строки кода внутри отступи на 4 пробела.",
        starter_code="age = int(input())\n\n# Добавь условие if / else\n",
        sample_input="20\n",
        expected_for_input=_age_output,
        required_nodes=("If",),
        required_calls=("input", "print"),
        required_operators=("GtE",),
        duration="7 минут",
        semantic_check="age_gate",
    ),
    Lesson(
        id="loops",
        title="Цикл for",
        subtitle="Повтори действие несколько раз без копирования строк.",
        concept=(
            "Цикл for проходит по значениям по очереди. range(1, 6) создаёт числа "
            "от 1 до 5: правая граница не включается."
        ),
        task="С помощью цикла выведи числа от 1 до 5 — каждое на новой строке.",
        hint="Попробуй: for number in range(1, 6): — и внутри цикла напечатай number.",
        starter_code="# Повтори print(...) пять раз с помощью цикла for\n",
        sample_input="",
        expected_for_input=_fixed_output("1\n2\n3\n4\n5"),
        required_nodes=("For",),
        required_calls=("range", "print"),
        duration="6 минут",
    ),
    Lesson(
        id="lists",
        title="Списки",
        subtitle="Собери несколько значений в одну удобную коллекцию.",
        concept=(
            "Список хранит несколько значений в квадратных скобках: numbers = [4, 7, 2]. "
            "Функция sum(numbers) складывает все числа из списка."
        ),
        task="Создай список [4, 7, 2, 9] и выведи сумму его чисел.",
        hint="Назови список numbers, а затем вызови print(sum(numbers)).",
        starter_code="# Создай список numbers и выведи сумму его элементов\n",
        sample_input="",
        expected_for_input=_fixed_output("22"),
        required_nodes=("List",),
        required_calls=("sum", "print"),
        duration="6 минут",
    ),
    Lesson(
        id="functions",
        title="Функции",
        subtitle="Упакуй повторно используемый кусочек программы в функцию.",
        concept=(
            "Функция начинается с def. Параметр получает значение при вызове, "
            "а return возвращает результат туда, где функцию вызвали."
        ),
        task=(
            'Создай функцию greet(name), которая возвращает приветствие. '
            'Вызови её для имени «Мир» и выведи результат.'
        ),
        hint='Напиши def greet(name):, верни f-строку через return, затем print(greet("Мир")).',
        starter_code="# Определи функцию greet(name)\n\n# Верни из неё приветствие и выведи результат вызова\n",
        sample_input="",
        expected_for_input=_fixed_output("Привет, Мир!"),
        required_nodes=("FunctionDef", "Return"),
        required_calls=("greet", "print"),
        duration="7 минут",
    ),
    Lesson(
        id="project",
        title="Мини-проект: температура",
        subtitle="Собери ввод, вычисления и вывод в маленькую программу.",
        concept=(
            "Для чисел с дробной частью используй float(input()). "
            "Формула перевода из градусов Цельсия в Фаренгейты: °F = °C × 9 / 5 + 32."
        ),
        task=(
            "Прочитай температуру в °C, вычисли градусы Fahrenheit по формуле "
            "выше и выведи результат. Пример: 25 °C → 77 °F."
        ),
        hint="Сохрани float(input()) в переменную, вычисли формулу и передай результат в print().",
        starter_code="# Переведи число из °C в °F: умножь на 9, раздели на 5 и прибавь 32\n",
        sample_input="25\n",
        expected_for_input=_fahrenheit_output,
        required_nodes=("BinOp",),
        required_calls=("input", "print"),
        required_operators=("Mult", "Div", "Add"),
        duration="10 минут",
    ),
)

LESSON_GUIDES: dict[str, LessonGuide] = {
    "first-print": LessonGuide(
        explanation=(
            "Python выполняет команды сверху вниз. print(...) показывает значение в окне "
            "«Результат». Круглые скобки после print обязательны. Если хочешь вывести текст, "
            "заключи его в кавычки."
        ),
        example_code='print("Я учусь!")',
        example_input="",
        example_output="Я учусь!",
        steps=(
            "Напиши команду print и открой круглые скобки: print(...).",
            "Внутри скобок поставь текст в кавычках.",
            "Нажми «Запустить»: текст появится в окне «Результат».",
            "Когда получится нужная фраза, нажми «Проверить»."
        ),
        parts=(
            ("print", "Встроенная команда для вывода на экран. Её не нужно брать в кавычки: Python должен распознать команду."),
            ("(", "Открывает вызов команды. Всё между круглыми скобками — значение, которое print получит для вывода."),
            ('"Я учусь!"', "Это текст. Кавычки показывают Python, где текст начинается и заканчивается; на экран они не выводятся."),
            (")", "Закрывает вызов print. Если забыть закрывающую скобку, Python сообщит о синтаксической ошибке."),
        ),
        common_mistake="Частая ошибка: написать print без скобок или забыть кавычки вокруг текста. Проверь, что у каждой открывающей скобки есть закрывающая.",
    ),
    "variables": LessonGuide(
        explanation=(
            "Представь подписанную коробку: имя переменной — это подпись, а значение — то, "
            "что лежит внутри. Знак = сохраняет значение в переменную. Чтобы вывести значение, "
            "напиши имя без кавычек: Python подставит содержимое коробки."
        ),
        example_code='message = "Привет!"\nprint(message)',
        example_input="",
        example_output="Привет!",
        steps=(
            'Создай переменную message и сохрани в неё текст «Аня»: message = "Аня".',
            "На следующей строке напиши print(message). Имя переменной здесь без кавычек.",
            "Нажми «Запустить» и проверь, что на экране появилось «Аня».",
            "Если результат верный, нажми «Проверить»."
        ),
        parts=(
            ("message", "Имя переменной. Его придумываешь ты; оно помогает обратиться к сохранённому значению."),
            ("=", "Знак присваивания: значение справа сохраняется под именем слева. Здесь это не вопрос «равно ли?»."),
            ('"Аня"', "Строка — текст между кавычками. Если кавычки убрать, Python решит, что Аня — имя другой переменной."),
            (
                "print(message)",
                "print выводит значение переменной. message без кавычек означает «возьми содержимое коробки». "
                'А print("message") вывел бы само слово message.',
            ),
        ),
        common_mistake='Частая ошибка: написать print("message"). Тогда программа напечатает слово message, а не значение «Аня». Убери кавычки вокруг имени переменной.',
    ),
    "input": LessonGuide(
        explanation=(
            "input() останавливает программу и ждёт строку от пользователя. В этой мастерской "
            "ввод уже подготовлен в поле под редактором справа. input() возвращает текст, "
            "а f-строка позволяет вставить значение переменной в приветствие: фигурные скобки "
            "показывают, где вывести значение."
        ),
        example_code='name = input()\nprint(f"Привет, {name}!")',
        example_input="Саша",
        example_output="Привет, Саша!",
        steps=(
            "В примере программа читает одну строку и сохраняет её в name.",
            'Напиши name = input(), чтобы прочитать имя из поля «Ввод для input()».',
            'Выведи приветствие через print(f"Привет, {name}!").',
            "Нажми «Запустить», посмотри результат, затем нажми «Проверить»."
        ),
        parts=(
            ("print(...) — вызов команды", "print отвечает за вывод. Скобки после него содержат один аргумент — значение, которое нужно показать."),
            (
                "f перед кавычкой",
                "Это не отдельная команда и не переменная. Буква f — префикс форматируемой строки; она стоит прямо перед кавычкой и говорит Python искать внутри строки выражения в фигурных скобках. Поэтому print(f\"...\") означает: передай print готовый текст, в котором сначала подставь значения.",
            ),
            ('"Привет, ...!"', "Кавычки ограничивают текст. Слова «Привет, » и знак ! — обычный текст, который будет показан как написан."),
            (
                "{name}",
                "Фигурные скобки в f-строке обозначают место подстановки. Python находит переменную name и вставляет её значение. Если name равно «Саша», получится «Привет, Саша!». Без f скобки и слово name вывелись бы буквально.",
            ),
            (
                "name = input()",
                "input() читает строку из поля «Ввод для input()». Знак = сохраняет прочитанное значение в переменную name; затем f-строка может его использовать.",
            ),
        ),
        common_mistake="Частая ошибка — забыть f перед кавычкой. Тогда Python не заменит {name} значением переменной и напечатает фигурные скобки как обычные символы.",
        comparison_code='print("Привет, {name}!")',
        comparison_output="Привет, {name}!",
        comparison_explanation="Здесь нет префикса f, поэтому фигурные скобки не обрабатываются — это просто текст.",
    ),
    "math": LessonGuide(
        explanation=(
            "Хотя человек вводит цифры, input() сначала получает их как текст. int(...) "
            "превращает этот текст в целое число, с которым можно считать. Каждый вызов "
            "input() читает следующую строку из поля ввода. Оператор + складывает числа."
        ),
        example_code="first = int(input())\nsecond = int(input())\nprint(first + second)",
        example_input="2\n3",
        example_output="5",
        steps=(
            "Прочитай первое число: first = int(input()).",
            "Прочитай второе число на следующей строке: second = int(input()).",
            "Сложи их и покажи ответ: print(first + second).",
            "В поле ввода числа должны стоять на отдельных строках. Попробуй пример 8 и 5."
        ),
        parts=(
            (
                "input()",
                "Считывает одну строку из поля ввода. Первый вызов забирает первую строку, второй — следующую.",
            ),
            (
                "int(...) ",
                "Преобразует введённый текст в целое число. Без int Python увидел бы строки «8» и «5», а не числа.",
            ),
            ("+", "Складывает два целых числа. После int(input()) результат будет 13, а не склеенный текст 85."),
            ("print(...) ", "Выводит вычисленную сумму в окно «Результат». Внутри скобок находится выражение first + second."),
        ),
        common_mistake="Частая ошибка: использовать input() без int(). Тогда значения остаются текстом: «8» + «5» даст «85», а не 13.",
    ),
    "conditions": LessonGuide(
        explanation=(
            "Условие отвечает на вопрос «правда это или нет?». Выражение age >= 18 проверяет, "
            "не меньше ли возраст 18. Если ответ «да», выполняется блок после if; если «нет» — "
            "блок после else. После if и else нужны двоеточия, а команды внутри блока надо "
            "сдвинуть вправо на четыре пробела."
        ),
        example_code=(
            'age = int(input())\n'
            'if age >= 18:\n'
            '    print("Можно")\n'
            'else:\n'
            '    print("Пока рано")'
        ),
        example_input="20",
        example_output="Можно",
        steps=(
            "В стартовом коде уже есть строка, которая читает возраст.",
            "Добавь строку if age >= 18:.",
            'С новой строки и с отступом в четыре пробела выведи своё сообщение о разрешении, например print("Можно проходить").',
            'Добавь else: и выведи другое сообщение о запрете, например print("Пока рано"). Текст может быть любым, если он ясно передаёт смысл.',
            "Для ручного запуска введи 20 или 15. Кнопка «Проверить» сама проверит 18 и 17 — вводить их не нужно."
        ),
        parts=(
            ("if", "Начинает проверку. Команды под ним выполняются только если выражение справа истинно."),
            (">=", "Оператор «больше или равно». Возраст 18 подходит; 17 — уже нет."),
            (":", "Двоеточие завершает строку условия и открывает блок команд, который относится к if."),
            ("отступ в 4 пробела", "Отступ показывает границы блока. Команды с одинаковым отступом после if выполняются вместе."),
            ("else", "Ветка «иначе»: выполняется, когда проверка после if ложна."),
        ),
        common_mistake="Частые ошибки: забыть двоеточие после if/else или не поставить отступ перед print. В Python отступ — часть структуры программы.",
    ),
    "loops": LessonGuide(
        explanation=(
            "Цикл for повторяет команды для каждого значения по очереди. range(1, 4) даёт "
            "числа 1, 2 и 3: число справа (4) служит границей и в последовательность не входит. "
            "Команда с отступом внутри цикла повторяется на каждом шаге."
        ),
        example_code="for number in range(1, 4):\n    print(number)",
        example_input="",
        example_output="1\n2\n3",
        steps=(
            "Начни цикл строкой for number in range(1, 6):.",
            "На следующей строке нажми Tab (или поставь 4 пробела) и напиши print(number).",
            "Почему 6? range не включает правую границу, поэтому получатся числа 1, 2, 3, 4, 5.",
            "Нажми «Запустить», чтобы увидеть каждое число на новой строке."
        ),
        parts=(
            ("for", "Ключевое слово, которое начинает цикл — повторение действий."),
            ("number", "Переменная цикла. На каждом повторе в неё по очереди записывается очередное число."),
            ("in", "Читается как «из»: дальше указана последовательность значений для перебора."),
            ("range(1, 6)", "Создаёт 1, 2, 3, 4, 5. Первое число — начало, второе — граница, которая не включается."),
            (": и отступ", "Двоеточие начинает тело цикла; строка с отступом показывает, что print повторяется на каждом шаге."),
        ),
        common_mistake="Частая ошибка: написать range(1, 5) и ждать число 5. Правая граница не входит в результат, поэтому для 1–5 нужно range(1, 6).",
    ),
    "lists": LessonGuide(
        explanation=(
            "Список хранит несколько значений в одном месте. Его записывают в квадратных "
            "скобках, а значения разделяют запятыми. Например, numbers — это имя списка. "
            "Функция sum(numbers) складывает все числа внутри него."
        ),
        example_code="points = [2, 3, 4]\nprint(sum(points))",
        example_input="",
        example_output="9",
        steps=(
            "Создай список numbers со значениями 4, 7, 2 и 9 в квадратных скобках.",
            "Запятые отделяют числа друг от друга: [4, 7, 2, 9].",
            "Покажи сумму командой print(sum(numbers)).",
            "Проверь, что программа вывела 22."
        ),
        parts=(
            ("numbers", "Имя переменной, в которой хранится весь список."),
            ("[ ]", "Квадратные скобки показывают начало и конец списка."),
            ("запятая", "Разделяет элементы списка: Python понимает, где заканчивается одно число и начинается следующее."),
            ("sum(numbers)", "Функция sum получает список и складывает все его числа. Для [4, 7, 2, 9] сумма равна 22."),
            ("print(...) ", "Показывает число, которое вернула sum."),
        ),
        common_mistake="Частая ошибка: забыть запятую между числами или одну из квадратных скобок. Запись списка должна выглядеть как [4, 7, 2, 9].",
    ),
    "functions": LessonGuide(
        explanation=(
            "Функция — это именованный набор команд, который можно вызывать. def создаёт "
            "функцию, а name в скобках — параметр, то есть место для передаваемого значения. "
            "return возвращает готовый результат. Чтобы запустить функцию, вызови её по имени "
            "и передай аргумент в скобках."
        ),
        example_code=(
            'def greet(name):\n'
            '    return f"Привет, {name}!"\n'
            'print(greet("Саша"))'
        ),
        example_input="",
        example_output="Привет, Саша!",
        steps=(
            "Создай функцию строкой def greet(name):.",
            'Внутри функции с отступом верни текст: return f"Привет, {name}!".',
            'После функции вызови её и выведи ответ: print(greet("Мир")).',
            "Обрати внимание: отступ показывает, какие строки принадлежат функции."
        ),
        parts=(
            ("def", "Ключевое слово, которое объявляет новую функцию."),
            ("greet", "Имя функции. По этому имени её можно вызвать позднее."),
            ("name в скобках", "Параметр — имя для значения, которое передадут функции при вызове."),
            ("return", "Возвращает результат. Это не то же самое, что print: return отдаёт значение программе, а print показывает его человеку."),
            (
                "greet(\"Мир\")",
                "Вызов функции. Строка «Мир» передаётся параметру name, после чего функция возвращает готовое приветствие.",
            ),
            ("отступ", "Строки с отступом после def составляют тело функции. Без отступа Python не поймёт, какие команды к ней относятся."),
        ),
        common_mistake="Частая ошибка: написать функцию, но не вызвать её. Строка def только создаёт функцию; чтобы она выполнилась, нужно написать greet(\"Мир\").",
    ),
    "project": LessonGuide(
        explanation=(
            "Для температуры может понадобиться дробное число, поэтому здесь нужен float(input()), "
            "а не int(input()). Формула перевода: Fahrenheit = Celsius × 9 / 5 + 32. "
            "Python сначала выполняет умножение и деление, затем сложение."
        ),
        example_code=(
            "celsius = float(input())\n"
            "fahrenheit = celsius * 9 / 5 + 32\n"
            "print(fahrenheit)"
        ),
        example_input="0",
        example_output="32.0",
        steps=(
            "Прочитай температуру: celsius = float(input()).",
            "Создай fahrenheit по формуле celsius * 9 / 5 + 32.",
            "Выведи результат через print(fahrenheit).",
            "Для задания введи 25: должно получиться 77 (или 77.0)."
        ),
        parts=(
            ("float(input())", "input() читает текст из поля ввода, а float(...) превращает его в дробное число."),
            ("celsius", "Переменная, в которой мы храним введённую температуру в градусах Цельсия."),
            ("* 9 / 5", "Умножение и деление из формулы перевода. Python выполняет их раньше сложения."),
            ("+ 32", "Добавляет 32 — так устроена формула перевода Цельсия в Фаренгейты."),
            ("print(fahrenheit)", "Показывает вычисленную температуру. Имя fahrenheit без кавычек означает значение переменной."),
        ),
        common_mistake="Частая ошибка: взять int(input()). int отбрасывает дробную часть, а для температуры нужна точность — используй float(input()).",
    ),
}


LESSON_BY_ID = {lesson.id: lesson for lesson in LESSONS}


MAX_RUNTIME_SECONDS = 4
MAX_SOURCE_CHARACTERS = 20_000
MAX_INPUT_BYTES = 16_000
MAX_OUTPUT_BYTES = 24_000
_OUTPUT_LIMIT_MESSAGE = "\n\n[Вывод остановлен: достигнут лимит 24 КБ.]\n"


def run_python(source: str, stdin: str = "") -> RunResult:
    """Запускает код отдельным процессом с таймаутом и ограничением вывода.

    Это не полноценная песочница: ученический код всё ещё запускается с правами
    текущего пользователя. В приложении и README это явно отмечено.
    """
    if len(source) > MAX_SOURCE_CHARACTERS:
        return RunResult(
            "Код слишком длинный для одного запуска. Сократи его до 20 000 символов.",
            returncode=1,
        )

    input_bytes = stdin.encode("utf-8", errors="replace")
    if len(input_bytes) > MAX_INPUT_BYTES:
        return RunResult(
            "Слишком много входных данных. Используй не больше 16 КБ.",
            returncode=1,
        )

    captured = bytearray()
    output_limited = threading.Event()
    process: subprocess.Popen[bytes] | None = None
    reader_thread: threading.Thread | None = None
    writer_thread: threading.Thread | None = None
    timed_out = False

    try:
        with tempfile.TemporaryDirectory(prefix="python-start-") as work_dir:
            script_path = Path(work_dir) / "lesson.py"
            script_path.write_text(source, encoding="utf-8")

            creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
            if getattr(sys, "frozen", False):
                # В .exe нельзя передать скрипт обычному python.exe: sys.executable — это
                # само приложение. Запускаем его второй раз в скрытом worker-режиме.
                command = [sys.executable, "--python-start-worker", str(script_path)]
            else:
                command = [sys.executable, "-I", "-X", "utf8", str(script_path)]
            process = subprocess.Popen(
                command,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                cwd=work_dir,
                creationflags=creationflags,
                bufsize=0,
            )

            def drain_output() -> None:
                assert process is not None and process.stdout is not None
                while True:
                    chunk = process.stdout.read(4096)
                    if not chunk:
                        break
                    remaining = MAX_OUTPUT_BYTES - len(captured)
                    if remaining > 0:
                        captured.extend(chunk[:remaining])
                    if len(chunk) > max(remaining, 0):
                        if not output_limited.is_set():
                            output_limited.set()
                            captured.extend(_OUTPUT_LIMIT_MESSAGE.encode("utf-8"))
                            try:
                                process.kill()
                            except OSError:
                                pass

            def send_input() -> None:
                assert process is not None and process.stdin is not None
                try:
                    process.stdin.write(input_bytes)
                    process.stdin.flush()
                except (BrokenPipeError, OSError):
                    pass
                finally:
                    try:
                        process.stdin.close()
                    except OSError:
                        pass

            reader_thread = threading.Thread(target=drain_output, daemon=True)
            writer_thread = threading.Thread(target=send_input, daemon=True)
            reader_thread.start()
            writer_thread.start()

            try:
                process.wait(timeout=MAX_RUNTIME_SECONDS)
            except subprocess.TimeoutExpired:
                timed_out = True
                process.kill()
                process.wait(timeout=2)

            writer_thread.join(timeout=0.2)
            reader_thread.join(timeout=1.5)
            if process.stdout is not None:
                process.stdout.close()
            returncode = process.returncode if process.returncode is not None else 1

    except (OSError, subprocess.SubprocessError) as exc:
        if process is not None and process.poll() is None:
            try:
                process.kill()
                process.wait(timeout=1)
            except (OSError, subprocess.SubprocessError):
                pass
        return RunResult(
            f"Не удалось запустить Python: {exc}",
            returncode=1,
        )

    output = captured.decode("utf-8", errors="replace")
    return RunResult(
        output=output,
        returncode=returncode,
        timed_out=timed_out,
        output_limited=output_limited.is_set(),
    )


_NODE_HINTS = {
    "If": "Добавь условие if / else.",
    "For": "Добавь цикл for, чтобы повторить действие.",
    "List": "Создай список в квадратных скобках, например [4, 7, 2, 9].",
    "FunctionDef": "Определи функцию с помощью def.",
    "Return": "Верни результат из функции с помощью return.",
    "BinOp": "Добавь математическое выражение.",
}
_CALL_HINTS = {
    "input": "Прочитай данные с помощью input().",
    "print": "Покажи ответ с помощью print().",
    "range": "Используй range(), чтобы получить последовательность чисел.",
    "sum": "Используй sum(), чтобы сложить элементы списка.",
    "greet": "Вызови свою функцию greet().",
}
_OPERATOR_HINTS = {
    "Add": "Добавь оператор сложения +.",
    "Mult": "Добавь оператор умножения *.",
    "Div": "Добавь оператор деления /.",
    "GtE": "Сравни возраст с помощью оператора >=.",
}


def _called_name(node: ast.expr) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return None


def _assignment_targets(tree: ast.AST) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            targets = node.targets
        elif isinstance(node, (ast.AnnAssign, ast.NamedExpr)):
            targets = [node.target]
        else:
            continue
        for target in targets:
            names.update(child.id for child in ast.walk(target) if isinstance(child, ast.Name))
    return names


def _operator_names(tree: ast.AST) -> set[str]:
    operators: set[str] = set()
    for node in ast.walk(tree):
        operator = getattr(node, "op", None)
        if operator is not None:
            operators.add(type(operator).__name__)
        for operator in getattr(node, "ops", ()):
            operators.add(type(operator).__name__)
    return operators


def _outputs_match(actual: str, expected: str) -> bool:
    # Убираем только переводы строки в конце: пробелы и форматирование ответа важны.
    actual = actual.replace("\r\n", "\n").rstrip("\n")
    expected = expected.replace("\r\n", "\n").rstrip("\n")
    if actual == expected:
        return True

    # Для дробного результата 77 и 77.0 считаются равными.
    if "\n" not in actual and "\n" not in expected:
        try:
            left, right = float(actual), float(expected)
        except ValueError:
            return False
        return math.isfinite(left) and math.isfinite(right) and math.isclose(
            left, right, rel_tol=1e-9, abs_tol=1e-9
        )
    return False


def _normalize_age_message(output: str) -> str:
    """Сводит регистр, ё/е, пробелы и пунктуацию к удобному виду."""
    normalized = unicodedata.normalize("NFKC", output).casefold().replace("ё", "е")
    normalized = re.sub(r"[^\w\s]", " ", normalized)
    return re.sub(r"\s+", " ", normalized).strip()


def _age_message_kind(output: str) -> str | None:
    normalized = _normalize_age_message(output)
    negative_phrases = (
        "запрещ",
        "нельзя",
        "отказ",
        "недоступ",
        "не доступ",
        "не разреш",
        "не допущ",
        "не допуска",
        "не вход",
        "не проход",
        "не пуск",
        "не впуск",
        "не мож",
        "не пропуск",
        "недопуст",
        "воспрещ",
        "отклон",
        "несовершеннолет",
        "пока рано",
        "рано",
        "позже",
        "закрыт",
        "невозмож",
        "denied",
        "not allowed",
        "access denied",
        "blocked",
        "no entry",
    )
    if any(phrase in normalized for phrase in negative_phrases):
        return "deny"
    if set(normalized.split()) & {"нет", "no"}:
        return "deny"

    positive_phrases = (
        "разреш",
        "доступ",
        "можно",
        "допущ",
        "допуска",
        "проход",
        "впущ",
        "входи",
        "войти",
        "добро пожал",
        "совершеннолет",
        "взросл",
        "открыт",
        "welcome",
        "allowed",
        "access granted",
        "enter",
    )
    if any(phrase in normalized for phrase in positive_phrases):
        return "allow"
    if set(normalized.split()) & {"да", "yes", "ok", "okay"}:
        return "allow"
    return None


def _check_age_gate(
    source: str,
    tree: ast.AST,
    runner: Callable[[str, str], RunResult],
) -> CheckResult:
    if not any(isinstance(node, ast.If) and node.orelse for node in ast.walk(tree)):
        return CheckResult(False, "Добавь ветку else: в ней должна быть команда для возраста меньше 18 лет.")

    outputs: list[tuple[int, str]] = []
    for age in (18, 17):
        result = runner(source, f"{age}\n")
        if result.timed_out:
            return CheckResult(False, "Программа выполнялась слишком долго. Проверь условие и циклы.", result)
        if result.output_limited:
            return CheckResult(False, "Слишком много вывода. Проверь, не печатает ли цикл без остановки.", result)
        if result.returncode != 0:
            return CheckResult(False, "Python нашёл ошибку при запуске. Посмотри подробности в окне результата.", result)
        outputs.append((age, result.output.strip()))

    adult_output = outputs[0][1]
    underage_output = outputs[1][1]
    combined = RunResult(
        output=(
            "Проверка двух случаев:\n"
            f"Возраст 18 → {adult_output or '(ничего не выведено)'}\n\n"
            f"Возраст 17 → {underage_output or '(ничего не выведено)'}"
        ),
        returncode=0,
    )
    adult_normalized = _normalize_age_message(adult_output)
    underage_normalized = _normalize_age_message(underage_output)
    if not adult_normalized or not underage_normalized:
        return CheckResult(False, "Добавь понятный вывод и в ветку if, и в ветку else.", combined)
    if adult_normalized == underage_normalized:
        return CheckResult(
            False,
            "Для 18 и 17 лет получился одинаковый ответ. Ветви if и else должны давать разные ответы.",
            combined,
        )
    if _age_message_kind(adult_output) == "deny":
        return CheckResult(
            False,
            "Для возраста 18 ответ звучит как запрет. В этой ветке должно быть разрешение.",
            combined,
        )
    if _age_message_kind(underage_output) == "allow":
        return CheckResult(
            False,
            "Для возраста 17 ответ звучит как разрешение. В ветке else должно быть отказано или сказано, что пока рано.",
            combined,
        )

    return CheckResult(
        True,
        "Зачёт! Ветви дают разные ответы для 18 и 17 лет. Формулировки свободные; ё и е считаются одинаковыми.",
        combined,
    )


def check_solution(
    lesson: Lesson,
    source: str,
    stdin: str,
    runner: Callable[[str, str], RunResult] = run_python,
) -> CheckResult:
    """Проверяет синтаксис, наличие нужных конструкций и результат программы."""
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        line = exc.lineno or 1
        detail = exc.msg or "проверь синтаксис"
        return CheckResult(False, f"Синтаксическая ошибка в строке {line}: {detail}.")

    node_names = {type(node).__name__ for node in ast.walk(tree)}
    missing_node = next((name for name in lesson.required_nodes if name not in node_names), None)
    if missing_node:
        return CheckResult(False, _NODE_HINTS.get(missing_node, "Добавь нужную конструкцию Python."))

    calls = {
        name
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        if (name := _called_name(node.func)) is not None
    }
    missing_call = next((name for name in lesson.required_calls if name not in calls), None)
    if missing_call:
        return CheckResult(False, _CALL_HINTS.get(missing_call, f"Добавь вызов {missing_call}()."))

    names = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
    missing_name = next((name for name in lesson.required_names if name not in names), None)
    if missing_name:
        return CheckResult(False, f"Используй переменную {missing_name} в коде.")

    assignments = _assignment_targets(tree)
    missing_assignment = next(
        (name for name in lesson.required_assignments if name not in assignments), None
    )
    if missing_assignment:
        return CheckResult(False, f"Создай переменную {missing_assignment} и присвой ей значение.")

    operators = _operator_names(tree)
    missing_operator = next(
        (name for name in lesson.required_operators if name not in operators), None
    )
    if missing_operator:
        return CheckResult(
            False,
            _OPERATOR_HINTS.get(missing_operator, "Проверь математическое выражение."),
        )

    if lesson.semantic_check == "age_gate":
        return _check_age_gate(source, tree, runner)

    expected = lesson.expected_for_input(stdin)
    if expected is None:
        return CheckResult(False, "Проверь входные данные: для этого задания нужны значения из примера.")

    result = runner(source, stdin)
    if result.timed_out:
        return CheckResult(False, "Программа выполнялась слишком долго. Проверь, не получился ли бесконечный цикл.", result)
    if result.output_limited:
        return CheckResult(False, "Слишком много вывода. Проверь, не печатает ли цикл без остановки.", result)
    if result.returncode != 0:
        return CheckResult(False, "Python нашёл ошибку при запуске. Посмотри подробности в окне результата.", result)
    if not _outputs_match(result.output, expected):
        return CheckResult(False, "Код запустился, но ответ пока не совпал с заданием. Сверь результат и условие.", result)

    return CheckResult(True, "Отлично! Задание выполнено — урок пройден.", result)
