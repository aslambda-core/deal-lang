# -*- coding: utf-8 -*-
"""DEAL — прототип генерации кода на C для этапа 4 (v0.10.0).
К исходному варианту QWEN добавлены проверки допустимости операций.

Числовой формат — f64. Деление возвращает float, остаток вычисляется
по правилу floor-mod. При делении на ноль возникает деление_на_ноль.
Имена отказов доступны через deal_last_otkaz() (setjmp/longjmp).
Сборка выполняется через cc -O2 -shared -fPIC -lm, вызов — через ctypes.

В C нет лимита шагов и глубины вызова, поэтому до генерации кода
проверяются следующие ограничения:
  - Циклы в графе вызовов запрещены из-за риска переполнения стека.
  - Для «для-каждого-до» нужна константа ≤ 2^53. Выше этой границы
    счётчик double может потерять точность. Переменная граница исключена.
  - С v0.10.1 локальную переменную нужно присвоить до чтения на всех
    путях. ВМ сообщает «нет_имени», а в C можно было бы получить 0.0.
  - С v0.10.1 «требует» должно быть выражением над входными данными.
    Проверку выполняет обёртка deal_tr_<имя> при вызове сделки.
    При прямом входе проверка пропускается, как и в ВМ. Два запуска CI
    дали 170/171, второй выявил расхождение на «ограниченная/2».
  - С v0.10.1 каждый путь завершается «верни» или «стой». Иначе ВМ
    возвращает пустое значение, а код на C мог бы вернуть 0.0.
  - Разрешены числовые входы и операции из _podderzhivaema.
  - Статическую проверку тела до генерации кода выполняет компилятор.

ЭМИТТЕР (доска СОВЕТ_DEAL): натив — твоя ступень 4; прототип лежит в
deal/ — твой вердикт жду на доске (реестр «один файл — один дежурный»).
"""
import ctypes
import os
import subprocess
import tempfile

_TR = {'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd', 'е': 'e', 'ё': 'e',
       'ж': 'zh', 'з': 'z', 'и': 'i', 'й': 'y', 'к': 'k', 'л': 'l', 'м': 'm',
       'н': 'n', 'о': 'o', 'п': 'p', 'р': 'r', 'с': 's', 'т': 't', 'у': 'u',
       'ф': 'f', 'х': 'h', 'ц': 'ts', 'ч': 'ch', 'ш': 'sh', 'щ': 'sch',
       'ъ': '', 'ы': 'y', 'ь': '', 'э': 'e', 'ю': 'yu', 'я': 'ya'}
_OPS = {"константа", "поле", "арифметика", "сравнение", "если",
        "для-каждого-до", "присваивание", "верни", "зов", "стой"}
_EXOPS = {"константа", "поле", "арифметика", "сравнение", "зов"}
ПРЕДЕЛ = 2 ** 53


class ГейтОтказ(Exception):
    """Причина, по которой генератор C не поддерживает эту сделку."""


class Imena:
    def __init__(self):
        self.m = {}
        self.used = set()

    def __call__(self, s):
        if s in self.m:
            return self.m[s]
        base = "".join(_TR.get(c, c) for c in s) or "id"
        base = "".join(c if (c.isalnum() or c == "_") else "_" for c in base)
        if base[0].isdigit():
            base = "_" + base
        n = base
        k = 2
        while n in self.used:
            n = "%s_%d" % (base, k)
            k += 1
        self.used.add(n)
        self.m[s] = n
        return n


def _podderzh(x, sdelki, videl):
    """Проверяет операции во всём дереве и вызовы числовых сделок.
    Рекурсия запрещена из-за отсутствия ограничения глубины стека в C."""
    if isinstance(x, dict):
        op = x.get("оп")
        if op is not None and op not in _OPS and op not in _EXOPS:
            return False
        if op == "зов":
            im = x.get("договор")
            if im not in sdelki:
                return False
            if any(v.get("тип") != "число" for v in sdelki[im].get("входы", [])):
                return False
            if len(x.get("аргументы", [])) != len(sdelki[im].get("входы", [])):
                return False
            if im not in videl:
                videl.add(im)
                if not _podderzh(sdelki[im]["тело"], sdelki, videl):
                    return False
        if op == "константа":
            zn = x.get("значение")
            if not isinstance(zn, (int, float)):
                return False
            if isinstance(zn, bool) or abs(zn) > ПРЕДЕЛ:
                return False  # [v0.10.1] f64-канон: > 2^53 теряет точность
        return all(_podderzh(v, sdelki, videl) for v in x.values())
    if isinstance(x, list):
        return all(_podderzh(v, sdelki, videl) for v in x)
    return True


def _cikly_zovov(sdelki, videl):
    """[проверка] цикл в графе вызовов поддержанных сделок → True (рекурсия в
    нативе запрещена: стек C без контракта глубины)."""
    sost = {}

    def obhod(im, stek):
        if im in stek:
            return True
        if sost.get(im):
            return False
        sost[im] = 1
        stek = stek | {im}

        def hod(x):
            if isinstance(x, dict):
                if x.get("оп") == "зов" and x.get("договор") in sdelki \
                        and obhod(x["договор"], stek):
                    return True
                return any(hod(v) for v in x.values())
            if isinstance(x, list):
                return any(hod(v) for v in x)
            return False

        return hod(sdelki[im].get("тело", []))

    return any(obhod(im, set()) for im in sdelki if im in videl)


def _chteniya(e, acc):
    """Имена, читаемые в выражении (поля-локалы, аргументы зовов)."""
    if isinstance(e, dict):
        if e.get("оп") == "поле":
            acc.add(e.get("имя"))
        for v in e.values():
            _chteniya(v, acc)
    elif isinstance(e, list):
        for v in e:
            _chteniya(v, acc)
    return acc


def _smotri_chteniya(e, est):
    """[проверка 4] любое чтение в выражении — из присвоенных имён."""
    for im in _chteniya(e, set()):
        if im not in est:
            raise ГейтОтказ(
                "натив-гейт: чтение «%s» до присваивания — в ВМ это отказ "
                "«нет_имени», натив молчал бы от 0.0" % im)


def _pripisano_do_chteniya(telo, est):
    """[проверка 4] «присвоение до чтения»: каждое чтение локала — после
    присваивания на ВСЕХ путях (консервативно: если-ветки — пересечение,
    присвоения из тела цикла наружу не выходят). Возвращает множество
    имён, присвоенных на всех путях к концу тела."""
    for st in telo:
        op = st.get("оп")
        if op == "присваивание":
            _smotri_chteniya(st.get("что", {}), est)
            est = est | {st["имя"]}
        elif op == "верни":
            _smotri_chteniya(st.get("что", {}), est)
        elif op == "если":
            _smotri_chteniya(st.get("условие", {}), est)
            d_to = _pripisano_do_chteniya(st.get("то", []), set(est))
            d_iz = _pripisano_do_chteniya(st.get("иначе", []), set(est))
            est = d_to & d_iz
        elif op == "для-каждого-до":
            _smotri_chteniya(st.get("до", {}), est)
            _pripisano_do_chteniya(st.get("тело", []),
                                   est | {st.get("переменная")})
    return est


def _granitsy(telo):
    """[проверка] «до» цикла — только константа ≤ 2^53 (переменная граница
    не доказывает завершение; double-счётчик врёт выше 2^53)."""
    for st in telo:
        op = st.get("оп")
        if op == "для-каждого-до":
            do = st.get("до", {})
            if do.get("оп") != "константа" \
                    or not isinstance(do.get("значение"), (int, float)) \
                    or abs(do["значение"]) > ПРЕДЕЛ:
                raise ГейтОтказ(
                    "натив-гейт: «до» цикла — только константа ≤ 2^53 "
                    "(в нативе нет топлива; переменная граница не доказывает "
                    "завершение)")
        if op == "если":
            _granitsy(st.get("то", []))
            _granitsy(st.get("иначе", []))
        elif op == "для-каждого-до":
            _granitsy(st.get("тело", []))


def _vse_puti_zakryty(telo):
    """[проверка 6] каждый путь тела кончается «верни» или «стой»: в ВМ
    падение с конца = пусто, а натив вернул бы 0.0. Цикл может не
    выполнить ни витка — тело цикла путь не закрывает."""
    for st in telo:
        op = st.get("оп")
        if op in ("верни", "стой"):
            return True
        if op == "если" and _vse_puti_zakryty(st.get("то", [])) \
                and _vse_puti_zakryty(st.get("иначе", [])):
            return True
    return False


def podderzhivaema(sdelka, sdelki):
    """Возвращает True для сделок, которые можно скомпилировать в C.
    Проверяет числовые входы, операции, отсутствие рекурсии, константные
    границы циклов ≤ 2^53, присваивания до чтения и завершение всех путей.
    Условие «требует» должно зависеть только от входов и поддерживаться
    генератором. Его проверяет обёртка при вызове сделки."""
    if any(v.get("тип") != "число" for v in sdelka.get("входы", [])):
        return False
    videl = {sdelka["имя"]}
    telo = sdelka.get("тело", [])
    treb = sdelka.get("требует")
    if treb is not None:
        if not _podderzh(treb, sdelki, videl):
            return False
        # [v0.10.1] требует проверяется ВМ по входам ДО тела — натив так же:
        # чтение в требует, чего нет среди входов, → не поддержана
        if _chteniya(treb, set()) - {v["имя"]
                                     for v in sdelka.get("входы", [])}:
            return False
    if not _podderzh(telo, sdelki, videl):
        return False
    if _cikly_zovov(sdelki, videl):
        return False
    try:
        for im in videl:
            t = sdelki[im]
            vhod_imena = {v["имя"] for v in t.get("входы", [])}
            _pripisano_do_chteniya(t.get("тело", []), vhod_imena)
            _granitsy(t.get("тело", []))
            if not _vse_puti_zakryty(t.get("тело", [])):
                return False  # Без «верни» или «стой» ВМ вернёт пустое значение, C — 0.0.
    except ГейтОтказ:
        return False
    return True


def _ex(e, I, treb):
    op = e["оп"]
    if op == "константа":
        return repr(float(e["значение"]))
    if op == "поле":
        return I(e["имя"])
    if op == "арифметика":
        l, r, c = _ex(e["лево"], I, treb), _ex(e["право"], I, treb), e["чем"]
        if c == "/":
            return "deal_div(%s,%s)" % (l, r)
        if c == "%":
            return "deal_mod(%s,%s)" % (l, r)
        return "(%s %s %s)" % (l, c, r)
    if op == "сравнение":
        return "(%s %s %s)" % (_ex(e["лево"], I, treb), e["чем"],
                               _ex(e["право"], I, treb))
    if op == "зов":
        # [v0.10.1] требует проверяется при вызове (контракт на зовущего, как
        # в ВМ; прямой вход сделки контракт не проверяет): зовём через
        # обёртку deal_tr_<имя>, она проверяет контракт
        im = e["договор"]
        gol = "deal_tr_%s" % I(im) if im in treb else I(im)
        return gol + "(" + ", ".join(_ex(a, I, treb)
                                     for a in e["аргументы"]) + ")"
    raise ValueError("оп " + op)


def _assigned(t, acc):
    for st in t:
        if st["оп"] == "присваивание":
            acc.add(st["имя"])
        if st["оп"] == "если":
            _assigned(st["то"], acc)
            _assigned(st.get("иначе", []), acc)
        if st["оп"] == "для-каждого-до":
            _assigned(st["тело"], acc)
    return acc


def _body(t, out, ind, I, treb):
    for st in t:
        op = st["оп"]
        if op == "присваивание":
            out.append("%s%s = %s;" % (ind, I(st["имя"]),
                                       _ex(st["что"], I, treb)))
        elif op == "верни":
            out.append("%sreturn %s;" % (ind, _ex(st["что"], I, treb)))
        elif op == "стой":
            out.append('%sdeal_refusal("%s");' % (ind, st["отказ"]))
        elif op == "если":
            out.append("%sif (%s) {" % (ind, _ex(st["условие"], I, treb)))
            _body(st["то"], out, ind + "  ", I, treb)
            out.append("%s} else {" % ind)
            _body(st.get("иначе", []), out, ind + "  ", I, treb)
            out.append("%s}" % ind)
        elif op == "для-каждого-до":
            v = I(st["переменная"])
            out.append("%sfor (double %s=0; %s<%s; ++%s) {" % (
                ind, v, v, _ex(st["до"], I, treb), v))
            _body(st["тело"], out, ind + "  ", I, treb)
            out.append("%s}" % ind)


def emit(sdelki):
    I = Imena()
    src = ['#include <stdint.h>', '#include <stddef.h>', '#include <math.h>',
           '#include <setjmp.h>',
           'static jmp_buf deal_jmp; static const char* deal_otkaz = NULL;',
           '__attribute__((noreturn)) static void deal_refusal(const char* n){ deal_otkaz=n; longjmp(deal_jmp,1); }',
           'static double deal_div(double a,double b){ if(b==0) deal_refusal("деление_на_ноль"); return a/b; }',
           'static double deal_mod(double a,double b){ if(b==0) deal_refusal("деление_на_ноль"); double r=fmod(a,b); if(r!=0 && ((r<0)!=(b<0))) r+=b; return r; }',
           'const char* deal_last_otkaz(void){ return deal_otkaz; }']
    treb = {n: d["требует"] for n, d in sdelki.items()
            if d.get("требует") is not None}
    for n, d in sdelki.items():
        src.append("double %s(%s);" % (I(n), ", ".join("double " + I(v["имя"])
                                                       for v in d["входы"])))
        if n in treb:
            src.append("static double deal_tr_%s(%s);"
                       % (I(n), ", ".join("double " + I(v["имя"])
                                          for v in d["входы"])))
    for n, d in sdelki.items():
        src.append("double %s(%s) {" % (I(n), ", ".join("double " + I(v["имя"])
                                                        for v in d["входы"])))
        for v in sorted(_assigned(d["тело"], set())):
            src.append("  double %s = 0;" % I(v))
        _body(d["тело"], src, "  ", I, treb)
        src.append("  return 0;\n}")
    # [v0.10.1] контракт требует — в обёртке ЗОВА (как в ВМ: судится при
    # зове и краевых пробах, НЕ в свидетелях и не при прямом входе)
    for n, treb_expr in treb.items():
        d = sdelki[n]
        parami = ", ".join("double " + I(v["имя"]) for v in d["входы"])
        src.append("static double deal_tr_%s(%s) { if (!(%s)) "
                   'deal_refusal("нарушен_договор"); return %s(%s); }'
                   % (I(n), parami, _ex(treb_expr, I, treb), I(n),
                      ", ".join(I(v["имя"]) for v in d["входы"])))
    for n, d in sdelki.items():
        args = ", ".join("double " + I(v["имя"]) for v in d["входы"])
        call = ", ".join(I(v["имя"]) for v in d["входы"])
        src.append("double call_%s(%s){ deal_otkaz=NULL; if(setjmp(deal_jmp)==0) return %s(%s); return 0; }"
                   % (I(n), args, I(n), call))
    return "\n".join(src), I


def sobrat(sdelki, katalog=None):
    katalog = katalog or tempfile.mkdtemp(prefix="deal_c_")
    src, I = emit(sdelki)
    os.makedirs(katalog, exist_ok=True)  # [v0.10.1] CI-ubuntu: rmtree по
    # несуществующей папке проходил молча — deal.c писался в никуда
    cf = os.path.join(katalog, "deal.c")
    so = os.path.join(katalog, "libdeal.so")
    with open(cf, "w", encoding="utf-8") as fh:
        fh.write(src)
    r = subprocess.run(["cc", "-O2", "-shared", "-fPIC", "-o", so, cf, "-lm"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("cc: " + r.stderr[-400:])
    return so, I


def zagruzit(so, sdelki, I):
    lib = ctypes.CDLL(so)
    lib.deal_last_otkaz.restype = ctypes.c_char_p
    for n, d in sdelki.items():
        f = getattr(lib, "call_" + I(n))
        f.argtypes = [ctypes.c_double] * len(d["входы"])
        f.restype = ctypes.c_double
    return lib


def zov(lib, sdelka, argy, I):
    f = getattr(lib, "call_" + I(sdelka["имя"]))
    val = f(*[float(a) for a in argy])
    otk = lib.deal_last_otkaz()
    if otk:
        return ("отказ", otk.decode("utf-8"))
    return ("знач", val)
