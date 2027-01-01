"""Print and parse lossless DEAL projections. Run --help for the commands."""
import argparse
from copy import deepcopy
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from deal import ast, kompilyator as compiler, proekciya as projection, vm


DEMO = """файл сумма
сделка плюс(а: число, б: число) -> число
  тело:
    верни а + б
  свидетель:
    а=2, б=3 -> 5
    а=0, б=0 -> 0"""
LANGS = ("rus", "eng")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def canonical(tree):
    return ast.kanon(tree).encode("utf-8")


def project(tree, lang):
    """Check all fields, including those a particular printer may not know."""
    require(isinstance(tree, dict) and tree.get("файл"),
            "Missing файл (file name). No name will be inferred from the path.")
    before = canonical(tree)
    text = projection.pechat(tree, lang)
    restored = projection.razobrat(text, lang)
    require(before == canonical(restored),
            "Projection changes canonical JSON. Keep the original .deal file.")
    require(projection.pechat(restored, lang) == text, "Projection is not stable.")
    return text


def parse(text, lang):
    """Accept only printer form, so duplicate fields and dropped syntax fail."""
    text = text.replace("\r\n", "\n").removesuffix("\n")
    tree = projection.razobrat(text, lang)
    printed = project(tree, lang)
    if printed != text:
        line = next((i for i, (a, b) in enumerate(zip(text, printed)) if a != b),
                    min(len(text), len(printed)))
        raise ValueError(f"Line {text.count(chr(10), 0, line) + 1} differs from printer form. "
                         "Check repeated fields, comments, whitespace and literals.")
    return tree


def demo(lang):
    """Execute only this built-in program. Conversion never runs user code."""
    original = parse(DEMO, "rus")
    text = project(original, lang)
    tree = parse(text, lang)
    require(canonical(tree) == canonical(original), "Demo changed during conversion.")
    with patch.dict(vm.РЕЖИМ, {"мемо": False}):
        compiler.stadija_1_2(tree)
        compiler.stadija_3(tree)
        results = compiler.stadija_4(tree, kesh=False)
    require(len(results) == 1 and results[0]["зелёная"], "Demo failed.")
    cases = results[0]["кейсы"]
    require([case["получили"] for case in cases] == [5, 0]
            and all(case["сошлось"] for case in cases), "Expected two passing witnesses.")
    return text


def probe_library(tree, path, lang):
    """Explain a failure with disposable copies. Never return a modified program."""
    probe = deepcopy(tree)
    probe["файл"] = path.stem
    try:
        project(probe, lang)
    except projection.ProekOtkaz:
        names = []
        for deal in probe["сделки"]:
            if "-" in deal["имя"]:
                names.append(deal["имя"])
                deal["имя"] = deal["имя"].replace("-", "_")
        require(names, f"Unclassified round-trip failure in {path.name}")
        project(probe, lang)
        return "missing файл and hyphen in " + ", ".join(names)
    return "missing файл"


def audit():
    corpus = sorted(path for folder in ("komponenty", "std")
                    for path in (ROOT / folder).rglob("*.deal"))
    require(all(any(p.is_relative_to(ROOT / folder) for p in corpus)
                for folder in ("komponenty", "std")), "Missing component or library corpus.")
    totals = {"json": [0, 0], "rus": [0, 0], "eng": [0, 0]}
    complete = supported = deals = 0
    for path in corpus:
        name = path.relative_to(ROOT).as_posix()
        tree = ast.zagruzit(str(path))
        data = canonical(tree)
        count = len(tree["сделки"])
        deals += count
        if "файл" not in tree and path.is_relative_to(ROOT / "std"):
            for lang in LANGS:
                try:
                    raw = projection.pechat(tree, lang)
                    restored = projection.razobrat(raw, lang)
                except projection.ProekOtkaz:
                    continue
                require(canonical(restored) == data, f"Unexpected field loss in {name}")
                raise ValueError(f"Review improved library support in {name}")
            reasons = {probe_library(tree, path, lang) for lang in LANGS}
            require(len(reasons) == 1, f"Language-dependent failure in {name}")
            print(f"UNSUPPORTED {name} (rus, eng) — {reasons.pop()}")
            continue
        texts = {"json": data.decode("utf-8")}
        for lang in LANGS:
            texts[lang] = project(tree, lang)
            require(canonical(parse(texts[lang], lang)) == data, name+" changed")
        complete += 1
        supported += count
        for key, text in texts.items():
            totals[key][0] += len(text)
            totals[key][1] += len(text.encode("utf-8"))
        print(f"ROUND TRIP {name} (rus, eng)")
    require(complete, "No reversible files to compare.")
    for lang in LANGS:
        demo(lang)
    print(f"Canonical bytes preserved in both languages: {complete}/{len(corpus)} files, "
          f"{supported}/{deals} deals in those files.")
    for key, (chars, size) in totals.items():
        print(f"{key}: {chars} characters, {size} UTF-8 bytes")
    print("SYNTAX AUDIT PASS")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--show", type=Path, metavar="FILE", help="print a .deal file as text")
    mode.add_argument("--parse", metavar="FILE", help="read printer form (or - for stdin) as JSON")
    mode.add_argument("--demo", action="store_true", help="run the two built-in checks and print the example")
    mode.add_argument("--audit", action="store_true", help="measure both languages over komponenty/ and std/")
    parser.add_argument("--lang", choices=LANGS, default="rus", help="keyword language (default rus)")
    args = parser.parse_args()
    try:
        if args.audit:
            audit()
            return 0
        if args.parse is not None:
            raw = sys.stdin.buffer.read() if args.parse == "-" else Path(args.parse).read_bytes()
            output = canonical(parse(raw.decode("utf-8"), args.lang))
        else:
            text = demo(args.lang) if args.demo else project(ast.zagruzit(str(args.show)), args.lang)
            output = (text + "\n").encode("utf-8")
        sys.stdout.buffer.write(output)
        return 0
    except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError, RecursionError,
            projection.ProekOtkaz, vm.DealOtkaz, compiler.Otkaz) as exc:
        print(f"DEAL syntax: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
