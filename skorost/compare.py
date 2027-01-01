"""Time fresh processes, including startup, imports and output, without builds.

Run with Python 3.11+ and optional --blood PATH and --rattle PATH to
prebuilt executables. Each executable receives one decimal integer N and
must print sum(i % 7 for i in range(N)) as one decimal line.
"""
import argparse
import json
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import time


ROOT = Path(__file__).resolve().parents[1]
REPEATS = 7
PYTHON = """
import sys
def checksum(n):
    total = 0
    for i in range(n):
        total += i % 7
    return total

print(checksum(int(sys.argv[1])))
"""

DEAL = """
import sys
sys.path.insert(0, ".")
from deal import vm

vm.РЕЖИМ.update(байткод=False, кодоген=False, мемо=False)

def field(name):
    return {"оп": "поле", "имя": name}

def constant(value):
    return {"оп": "константа", "значение": value}

def binary(op, left, right):
    return {"оп": "арифметика", "чем": op, "лево": left, "право": right}

checksum = {
    "имя": "checksum",
    "входы": [{"имя": "n", "тип": "число"}],
    "тело": [
        {"оп": "присваивание", "имя": "total", "что": constant(0)},
        {"оп": "для-каждого-до", "переменная": "i", "до": field("n"),
         "тело": [
             {"оп": "присваивание", "имя": "total",
              "что": binary("+", field("total"), binary("%", field("i"), constant(7)))}
         ]},
        {"оп": "верни", "что": field("total")}
    ]
}
print(vm.zov_sdelki(checksum, [int(sys.argv[1])], {"checksum": checksum}))
"""


def cpu_model():
    try:
        if sys.platform == "win32":
            import winreg
            key = r"HARDWARE\DESCRIPTION\System\CentralProcessor\0"
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key) as cpu:
                return winreg.QueryValueEx(cpu, "ProcessorNameString")[0].strip()
        if sys.platform == "linux":
            with open("/proc/cpuinfo", encoding="utf-8") as cpu:
                for line in cpu:
                    label, _, value = line.partition(":")
                    if label.strip() in ("model name", "Hardware") and value.strip():
                        return value.strip()
    except OSError:
        pass
    return platform.machine()


def measure(name, command, n, expected):
    argv = [*command, str(n)]
    try:
        start = time.perf_counter_ns()
        child = subprocess.run(argv, cwd=ROOT, stdin=subprocess.DEVNULL,
                               capture_output=True, timeout=30, shell=False)
        elapsed = time.perf_counter_ns() - start
    except (OSError, subprocess.TimeoutExpired) as error:
        raise SystemExit(f"{name}, N={n}: {type(error).__name__}") from None
    if child.returncode:
        raise SystemExit(f"{name}, N={n}: exit {child.returncode}")
    if child.stdout not in (f"{expected}\n".encode(), f"{expected}\r\n".encode()):
        raise SystemExit(f"{name}, N={n}: expected exactly one line with {expected}")
    return elapsed / 1_000_000


def run_case(commands, n):
    # The formula is only the independent oracle, never the timed workload.
    groups, tail = divmod(n, 7)
    expected = 21 * groups + tail * (tail - 1) // 2
    order = list(commands)
    samples = {name: [] for name in order}
    for trial in range(1 + REPEATS):
        for name in order:
            value = measure(name, commands[name], n, expected)
            if trial:
                samples[name].append(value)
        order = order[1:] + order[:1]

    results = {name: {"raw_ms": values, "median_ms": statistics.median(values)}
               for name, values in samples.items()}
    for name in ("blood", "rattle"):
        results.setdefault(name, None)
    return {"n": n, "checksum": expected, "results": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blood", type=Path)
    parser.add_argument("--rattle", type=Path)
    args = parser.parse_args()
    interpreter = [sys.executable, "-B", "-I", "-X", "utf8", "-c"]
    commands = {"python": [*interpreter, PYTHON], "deal": [*interpreter, DEAL]}
    unavailable = {}
    for name, path in vars(args).items():
        if path is None:
            unavailable[name] = f"No executable supplied via --{name}"
        elif not path.is_file() or path.suffix.lower() in (".cmd", ".bat"):
            raise SystemExit(f"{name}: expected an executable file")
        else:
            commands[name] = [str(path.resolve())]

    report = {
        "cpu": cpu_model(),
        "os": f"{platform.system()} {platform.release()}",
        "arch": platform.machine(),
        "python": f"{platform.python_implementation()} {platform.python_version()}",
        "metric": "wall time in ms per fresh process, including startup and output, excluding build",
        "workload": "sum(i % 7 for i in range(n)), Deal AST, memo off",
        "warmups": 1,
        "repeats": REPEATS,
        "unavailable": unavailable,
        "cases": [run_case(commands, n) for n in (200, 20000)],
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
