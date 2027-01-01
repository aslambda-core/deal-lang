# Время запуска программ

Сравниваем, сколько пользователь ждёт вывода небольшой программы. Измеряем время от вызова процесса до его завершения. В него входят запуск, загрузка модулей, цикл и вывод ответа. Сборку выполняем до начала теста.

Во всех реализациях аргумент N задаёт число итераций. Программа складывает остатки от деления каждого целого числа от 0 до N − 1 на 7. Для проверки используем отдельную формулу. Если N = 7q + r, то сумма равна 21q + r(r − 1)/2. При N = 200 ожидаем 594, при N = 20 000 ожидаем 59 997.

| Реализация | 200, мс | 20 000, мс |
|---|---:|---:|
| [DEAL, интерпретатор дерева на Python](compare.py) | 150,240 | 278,060 |
| [CPython 3.14.6](compare.py) | 59,403 | 77,878 |
| [Blood 0.0.30](checksum.blood) | 16,492 | 16,501 |
| [Rattle](checksum.rt) | Не измерено | Не измерено |

[Результаты всех запусков](process-results.json) получены 1 января 2027 года на одной машине с Windows 10 Pro 22H2, Intel Xeon E5-2690 v2. Для каждой пары программы и размера входа выполняется один предварительный запуск, затем семь измерений с чередованием порядка. В таблице приведены медианы в миллисекундах. Сбой, тайм-аут или неверный ответ прерывает тест. Пропущенные реализации получают `null`.

DEAL загружает виртуальную машину и строит дерево. Режимы байткода, генерации кода и запоминания результатов выключены. Blood выполняет собранный заранее машинный код. Для коротких задач расходы на запуск могут скрыть стоимость цикла. Результаты нельзя использовать для вывода о скорости машинного кода DEAL или о скорости отдельной операции.

## Как повторить

Нужны Python 3.11 или новее и копия этого репозитория. Все команды, кроме сборки Rattle, выполняются из корня проекта. Для начала запустите две встроенные реализации.

```sh
python -B -I -X utf8 skorost/compare.py
```

[Прежний тест](bench.py) измеряет отдельные операции внутри одного процесса. Запуск `python skorost/bench.py аст` сохранит результат в `skorost/rezultat.json`. Старые данные о машинном коде на сайте относятся к отдельному экспериментальному компилятору.

### Blood

Для опубликованного замера использованы [Blood 0.0.30](https://github.com/anomalyco/blood/releases/tag/v0.0.30), Clang 20.1.8, Windows SDK и MSVC. Инструкции для [Windows](https://github.com/anomalyco/blood/blob/v0.0.30/docs/windows-bootstrap.md). В пустом временном каталоге команда `blood new checksum` создаёт проект с точкой входа `checksum.main`. Замените сгенерированный main.blood содержимым [checksum.blood](checksum.blood). Пример для PowerShell создаёт временный каталог за пределами репозитория.

```powershell
$work = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString())
$source = (Resolve-Path ./skorost/checksum.blood).Path
New-Item -ItemType Directory -Path $work | Out-Null
Push-Location $work
try {
    $env:BLOOD_CPU = 'x86-64'
    blood new checksum
    Set-Location checksum
    Copy-Item -LiteralPath $source -Destination ./main.blood
    blood check
    blood build --release --offline -o "$work/sum-blood.exe"
} finally { Pop-Location }
python -B -I -X utf8 skorost/compare.py --blood "$work/sum-blood.exe"
```

### Rattle

[Исходник](checksum.rt) использует диалект Rust в Rattle. Компиляция и запуск пока не проверены. У тестового процессора нет AVX2. [Инструкция Rattle](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/README.md) описывает требования к Linux x86-64, памяти и сборке. Пример команды для этой версии после подготовки компилятора, из каталога `rattle/` в его репозитории. Переменная `DEAL` должна содержать абсолютный путь к репозиторию DEAL без пробелов.

```bash
bazel build --output_groups=code //library/{core,os,access,heap,global,alloc,std}
libs=(core os access heap global alloc std)
args=()
for lib in "${libs[@]}"; do
  args+=("$lib=bazel-bin/library/$lib/$lib.rti")
done
build/rattle build --unproved --crate-name checksum --output build/sum-rattle \
  --library-crates core,os,access,heap,global,alloc,std "${args[@]}" \
  "checksum=$DEAL/skorost/checksum.rt,core,std"
```

Здесь `--unproved` пропускает доказательства. Такой запуск проверяет ответы только на заданных входах. Запускайте неподтверждённую сборку в изолированной среде. Не подставляйте результат rustc вместо Rattle.

Для общего сравнения соберите оба исполняемых файла на одном совместимом компьютере. Повторите весь тест там, включая Python и DEAL. Сохраните версии компиляторов, флаги, номер ревизии Rattle и исходный протокол. Нельзя добавлять данные другого компьютера в приведённую выше таблицу.

```bash
python3 -B -I -X utf8 skorost/compare.py --blood "$BLOOD_EXE" --rattle "$RATTLE_EXE"
```

## English summary

The benchmark measures complete process time in milliseconds. Each executable accepts a decimal N and prints the sum of i % 7 for 0 ≤ i < N. It checks every answer and reports seven samples after one warm-up per input. The Rattle entry is untested and has no timing. For a comparable result, build both executables and rerun all implementations on the same host.