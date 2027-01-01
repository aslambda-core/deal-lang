# DEAL — the language of contracts

**Can one extra test catch a rounding bug that five tests missed?**
[Try the challenge](https://deal-lang.lteam.ru/en/challenge.html) ·
[Задача на русском](https://deal-lang.lteam.ru/challenge.html) ·
[Русский README](#deal--язык-договоров)

DEAL is an experimental programming language for people and tools that
build programs from contracts. A **witness** is an input paired with an
expected value or a named refusal. The compiler runs these examples when
it checks a program.

## Where did the last cent go?

Split 100 cents three ways. Giving everyone 33 cents accounts for only 99.
[Run the split in DEAL](https://deal-lang.lteam.ru/en/split.html#100/3),
then try [two cents for five people](https://deal-lang.lteam.ru/en/split.html#2/5).
The browser runs the program and checks the result against integer arithmetic.
Open the program below the result or copy a link with your numbers.

[中文版 · 100 分如何分给三个人？](https://deal-lang.lteam.ru/cn/split.html#100/3)

## Try the witness lab

From the repository root, run the [lab](examples/witness_lab.py) with
Python 3.11 or later. It uses the standard library and the compiler in
this checkout. No package installation is needed.

```sh
python -B -I -X utf8 examples/witness_lab.py
```

The [price component](komponenty/cena_za_ednicu.deal) divides a monthly
cost by the number of people and rounds the result to two decimal places.
The lab makes a copy in memory and changes the precision to one decimal
place. Both versions pass the two division examples and the three price
examples, including the expected refusals for division by zero.

Now split 100 between three people. Here is the sixth witness, in DEAL's
JSON format. The input names mean *monthly cost* and *people*.

```json
{"вход": {"месячный": 100, "человек": 3}, "выход": 33.33}
```

```text
Original witnesses: 2 decimals 5/5 | 1 decimal 5/5
With 100 / 3: 2 decimals 6/6 | 1 decimal 5/6
Expected 33.33 | got 33.33 and 33.3
WITNESS LAB PASS
```

**Why does the lab pass?** The sixth witness exposes exactly the intended
difference. Passing every original example still left two possible
rounding rules. A witness checks the behavior it describes. Other inputs
can reveal other mistakes.

**Have another counterexample?** [Share](https://github.com/aslambda-core/deal-lang/issues/1) the smallest input you found,
the expected value or refusal, the actual outcome and the version you ran.
An especially useful example distinguishes two programs that agree on all
existing witnesses.

## Process benchmarks

[Run the benchmark](skorost/README.md) or inspect the [raw timings](skorost/process-results.json).
A fresh process computes a checksum and prints it. Results cover the DEAL AST
interpreter, CPython and Blood. The Rattle source is untested and has no timing.

## Reading DEAL syntax

The demo checks two additions and prints the **projection**, a readable
view of the program tree stored as JSON in a `.deal` file. The two rows
under `свидетель` specify the expected sums.

```sh
python -B -I -X utf8 examples/syntax_lab.py --demo
```

```text
файл сумма
сделка плюс(а: число, б: число) -> число
  тело:
    верни а + б
  свидетель:
    а=2, б=3 -> 5
    а=0, б=0 -> 0
```

See [Syntax](SYNTAX.md) for the parser, examples and limits on converting
a projection back to the original tree.

## How a component works

- A `.deal` file contains a canonical syntax tree in JSON. The
  [projection tools](deal/proekciya.py) render and parse readable views.
- [Transformations](deal/prevrashenie.py) edit the tree. Imports pin
  dependencies by content hash. The full compiler records a build history.
- The [compiler](deal/kompilyator.py) checks program structure, resolves
  calls and runs witnesses in the [virtual machine](deal/vm.py). A
  diagnostic identifies the stage, the cause and a suggested correction.
- Explore the [standard library](std/), [numeric rules](KANON_CHISLA.md)
  and [browser interpreter](deal.js).

## Pilot status

In **v0.10.1**, a long-running Python process that switches programs can
reuse a memoized result from a previous program. For comparisons, set
`DEAL_MEMO=0` **before starting Python** or start a fresh process for
each version. The lab disables VM memoization and the compiler's stage 4
cache. It leaves the component and build history unchanged.

[Project website](https://deal-lang.lteam.ru/en/) ·
[GitHub](https://github.com/aslambda-core/deal-lang) ·
[GitFlic](https://gitflic.ru/project/as_lambda/deal-lang)

## License

[MIT](LICENSE)

---

# DEAL — язык договоров

**Какой пример обнаружит ошибку округления, которую пропустили пять проверок?**
[Решить задачу](https://deal-lang.lteam.ru/challenge.html) ·
[Открыть пример на Python](examples/witness_lab.py)

DEAL — экспериментальный язык программирования с договорами. **Свидетель** задаёт вход и ожидаемый результат
или именованный отказ. Компилятор исполняет эти примеры при проверке
программы.

## Куда делась последняя копейка?

Если из рубля выдать троим по 33 копейки, получится 99 копеек.
[Разделите рубль в DEAL](https://deal-lang.lteam.ru/split.html#100/3),
а затем попробуйте [раздать две копейки пятерым](https://deal-lang.lteam.ru/split.html#2/5).
Браузер выполнит программу и сверит ответ с независимым расчётом
в целых числах. Под результатом можно раскрыть код и скопировать ссылку
со своими числами.

## Проверьте два варианта расчёта

Запустите из корня репозитория под Python 3.11 или новее. Достаточно
стандартной библиотеки и компилятора из этого репозитория.

```sh
python -B -I -X utf8 examples/witness_lab.py
```

[Компонент цены](komponenty/cena_za_ednicu.deal) делит месячные расходы
на число человек и округляет ответ до двух знаков после запятой.
Скрипт создаёт копию в памяти и меняет точность на один знак.
Обе версии проходят два примера для деления и три для расчёта цены.
В том числе обе правильно отказываются делить на ноль.

Разделим 100 на троих. Добавим к расчёту цены ещё одного свидетеля.

```json
{"вход": {"месячный": 100, "человек": 3}, "выход": 33.33}
```

Исходная версия возвращает 33,33 и проходит **6 из 6** проверок.
Изменённая возвращает 33,3 и проходит **5 из 6**. Строка
`WITNESS LAB PASS` означает, что эксперимент воспроизвёл именно эту
разницу. Другие входы могут выявить ошибки, которых нет в примерах.

**Нашли другой контрпример?** [Пришлите](https://github.com/aslambda-core/deal-lang/issues/1) минимальный вход, ожидаемое
значение или отказ, фактический результат и версию компилятора.
Особенно полезен пример, на котором расходятся две программы,
проходящие все имеющиеся проверки.

## Как сравнить время запуска

[Методика и команды запуска](skorost/README.md) · [Результаты измерений](skorost/process-results.json)

Для каждого входа проверяем ответ и измеряем время от запуска процесса до
завершения. Есть результаты для интерпретатора DEAL, CPython и Blood.
Исходник для Rattle подготовлен, но пока не проверен.

## Как читать код DEAL

Запустите пример из корня репозитория. Программа проверит два сложения
и выведет **проекцию** — текстовое представление дерева программы.
В файле `.deal` это дерево хранится в JSON. В разделе `свидетель` после
стрелки указана ожидаемая сумма.

```sh
python -B -I -X utf8 examples/syntax_lab.py --demo
```

```text
файл сумма
сделка плюс(а: число, б: число) -> число
  тело:
    верни а + б
  свидетель:
    а=2, б=3 -> 5
    а=0, б=0 -> 0
```

В [описании синтаксиса](SYNTAX.md) показано, как получить проекцию
из файла и в каких случаях её можно разобрать обратно без потерь.

## Устройство компонента

- Файл `.deal` хранит каноническое дерево программы в JSON.
  [Проекции](deal/proekciya.py) позволяют печатать и разбирать читаемый текст.
- [Превращения](deal/prevrashenie.py) изменяют дерево. Импорт фиксирует
  зависимость по хешу содержимого. Полная сборка ведёт журнал изменений.
- [Компилятор](deal/kompilyator.py) проверяет структуру и вызовы, затем
  запускает свидетелей в [виртуальной машине](deal/vm.py). При отказе
  он указывает стадию, причину и возможное исправление.
- В репозитории есть [стандартная библиотека](std/),
  [правила вычислений](KANON_CHISLA.md), [описание пакета](README.paketa.md)
  и [браузерный интерпретатор](deal.js).

## Ограничение пилота

В **v0.10.1** при смене программ в одном долгоживущем процессе Python
может повторно использоваться результат предыдущей программы. Перед
сравнением версий задайте `DEAL_MEMO=0` в окружении **до запуска Python**
или запускайте каждую версию в отдельном процессе. В скрипте отключены
мемоизация ВМ и кеш четвёртой стадии компилятора. Исходный компонент и
журнал сборки остаются без изменений.

[Сайт проекта](https://deal-lang.lteam.ru/) ·
[GitHub](https://github.com/aslambda-core/deal-lang) ·
[GitFlic](https://gitflic.ru/project/as_lambda/deal-lang) ·
[Лицензия MIT](LICENSE)

## Website · Сайт

The public site lives in [website/](website/). The browser interpreter comes
from [deal.js](deal.js) in the repository root. To preview a clean checkout
with Python 3.11 or newer, choose an unused output directory and run

```sh
python -B -I -X utf8 tools/build_site.py ../deal-preview
python -m http.server 8000 --bind 127.0.0.1 --directory ../deal-preview
```

Open [the preview](http://127.0.0.1:8000/en/) or
[русскую версию](http://127.0.0.1:8000/). The build validates the file list,
internal links and sitemap. Publication follows successful `website` and
`proverka` checks on `main`. See the [deployed commit](https://deal-lang.lteam.ru/revision.json).
