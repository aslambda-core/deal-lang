# DEAL — the language of contracts

**Can one extra test catch a rounding bug that five tests missed?**
[Try the challenge](https://deal-lang.lteam.ru/en/challenge.html) ·
[Задача на русском](https://deal-lang.lteam.ru/challenge.html) ·
[Русский README](#deal--язык-договоров)

DEAL is an experimental programming language for people and tools that
build programs from contracts. A **witness** is an input paired with an
expected value or a named refusal. The compiler runs these examples when
it checks a program.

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

**Have another counterexample?** Share the smallest input you found,
the expected value or refusal, the actual outcome and the version you ran.
An especially useful example distinguishes two programs that agree on all
existing witnesses.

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
[GitFlic](https://gitflic.ru/project/1-sadykov-ru/deal-lang)

## License

[MIT](LICENSE)

---

# DEAL — язык договоров

**Какой пример обнаружит ошибку округления, которую пропустили пять проверок?**
[Решить задачу](https://deal-lang.lteam.ru/challenge.html) ·
[Открыть пример на Python](examples/witness_lab.py)

DEAL — экспериментальный язык для людей и инструментов, которые строят
программы по договорам. **Свидетель** задаёт вход и ожидаемый результат
или именованный отказ. Компилятор исполняет эти примеры при проверке
программы.

## Проверьте два варианта расчёта

Запустите из корня репозитория под Python 3.11 или новее. Достаточно
стандартной библиотеки и компилятора из этого репозитория.

```sh
python -B -I -X utf8 examples/witness_lab.py
```

[Компонент цены](komponenty/cena_za_ednicu.deal) делит месячные расходы
на число человек и округляет ответ до двух знаков после запятой.
Лаборатория создаёт копию в памяти и меняет точность на один знак.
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

**Нашли другой контрпример?** Пришлите минимальный вход, ожидаемое
значение или отказ, фактический результат и версию компилятора.
Особенно полезен пример, на котором расходятся две программы,
проходящие все имеющиеся проверки.

## Устройство компонента

- Файл `.deal` хранит каноническое дерево программы в JSON.
  [Проекции](deal/proekciya.py) позволяют печатать и разбирать читаемый текст.
- [Превращения](deal/prevrashenie.py) изменяют дерево. Ввоз фиксирует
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
или запускайте каждую версию в отдельном процессе. В лаборатории отключены
мемоизация ВМ и кеш четвёртой стадии компилятора. Исходный компонент и
журнал сборки остаются без изменений.

[Сайт проекта](https://deal-lang.lteam.ru/) ·
[GitHub](https://github.com/aslambda-core/deal-lang) ·
[GitFlic](https://gitflic.ru/project/1-sadykov-ru/deal-lang) ·
[Лицензия MIT](LICENSE)
