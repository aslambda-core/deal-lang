"""Show how a single witness distinguishes two rounding rules.

Run from the repository root with Python 3.11 or later:
    python -B -I -X utf8 examples/witness_lab.py
"""

from copy import deepcopy
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from deal import ast, kompilyator as compiler, vm

SOURCE = ROOT / "komponenty" / "cena_za_ednicu.deal"
PRICE = "цена_за_единицу"
NEW_CASE = {"вход": {"месячный": 100, "человек": 3}, "выход": 33.33}


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def trial(source, decimals, extra):
    """Compile a fresh in-memory copy, stopping before registry and history writes."""
    program = deepcopy(source)
    price = next(s for s in program["сделки"] if s["имя"] == PRICE)
    rounding = price["тело"][-1]["что"]
    digits = rounding["аргументы"][1]
    check(rounding["договор"] == "округлено" and digits == {"оп": "константа", "значение": 2},
          "Expected the original two-decimal rounding rule")
    digits["значение"] = decimals
    if extra:
        price["свидетель"].append(deepcopy(NEW_CASE))

    compiler.stadija_1_2(program)
    compiler.stadija_3(program)
    reports = compiler.stadija_4(program, kesh=False)
    cases = {report["сделка"]: report["кейсы"] for report in reports}
    check(len(reports) == 2 and set(cases) == {"деление", PRICE}, "Unexpected set of deals")
    check(len(cases["деление"]) == 2 and len(cases[PRICE]) == 3 + int(extra),
          "The lab expects two division witnesses and three original price witnesses")

    # Stage 4 compares the actual refusal code with the one in each witness.
    for rows in cases.values():
        value, refusal = rows[:2]
        check(value["сошлось"] and value["получили"] == 25000, "Unexpected quotient")
        check(refusal["сошлось"] and refusal["ожидали"] == "отказ деление_на_ноль",
              "Expected an explicit division-by-zero refusal")
    zero = cases[PRICE][2]
    check(zero["сошлось"] and zero["получили"] == 0, "Zero price must remain zero")

    actual = None
    if extra:
        last = cases[PRICE][-1]
        actual = last["получили"]
        check(last["ожидали"] == 33.33 and actual == (33.33 if decimals == 2 else 33.3),
              f"Unexpected result for 100 / 3 at {decimals} decimal places")
        check(last["сошлось"] is (decimals == 2), "Unexpected witness verdict")

    rows = cases["деление"] + cases[PRICE]
    passed = sum(row["сошлось"] for row in rows)
    check(passed == 5 + int(extra and decimals == 2), "Unexpected witness count")
    return f"{passed}/{len(rows)}", actual


def main():
    source = ast.zagruzit(str(SOURCE))
    # v0.10.1 can reuse results across program variants in a long-lived process.
    with patch.dict(vm.РЕЖИМ, {"мемо": False}):
        original, _ = trial(source, 2, False)
        changed, _ = trial(source, 1, False)
        extended, two = trial(source, 2, True)
        exposed, one = trial(source, 1, True)

    print(f"Original witnesses: 2 decimals {original} | 1 decimal {changed}")
    print(f"With 100 / 3: 2 decimals {extended} | 1 decimal {exposed}")
    print(f"Expected {NEW_CASE['выход']} | got {two} and {one}")
    print("WITNESS LAB PASS")


if __name__ == "__main__":
    main()
