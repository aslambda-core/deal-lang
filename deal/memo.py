# -*- coding: utf-8 -*-
"""DEAL — мемоизация чистых сделок с учётом шагов (v0.10.0).
Подход предложен QWEN. Реализация проверяется сравнительными тестами.

kesh.chistaya проверяет, что сделка и вызываемые ею сделки обходятся
без файлового хранилища и операции «время». Для таких сделок можно
повторно использовать результат вызова с теми же аргументами.

При обращении к кешу учитываются все шаги исходного вычисления, включая
вложенные вызовы. Отказы также сохраняются, кроме «топливо» и «глубина».
Они зависят от контекста вызова.

Ключ проверки чистоты состоит из id сделки и id словаря сделок. В ключ
результата входят id сделки и аргументы. Хешируемые аргументы хранятся
в виде кортежа, остальные сериализуются в JSON с сортировкой ключей.
В JSON значения 1 и 1.0 могут дать разные ключи.

Кеши существуют в течение всего процесса. При смене программ Python
может повторно использовать id объектов. Между программами вызывайте
sbros() или запускайте серию с DEAL_MEMO=0. По умолчанию мемоизация
включена через РЕЖИМ["мемо"].
"""
import json
import os

# Оба словаря сохраняются до вызова sbros() или завершения процесса.
_МЕМО = {}
_ЧИСТ = {}
_dkesh = None


def sverni(sdelka, argy, sdelki, basa):
    """При наличии записи возвращает результат и учитывает все его шаги.
    Иначе вызывает basa для проверки глубины, условия «требует» и исполнения
    тела сделки, затем сохраняет результат."""
    global _dkesh
    import deal.vm as dvm

    vhody = sdelka.get("входы", [])
    memo = None
    if dvm.РЕЖИМ.get("мемо"):
        if _dkesh is None:
            from deal import kesh as _dkesh_mod
            _dkesh = _dkesh_mod
        ck = (id(sdelka), id(sdelki))
        ch = _ЧИСТ.get(ck)
        if ch is None:
            ch = _dkesh.chistaya(sdelka, sdelki)
            _ЧИСТ[ck] = ch
        if ch:
            try:
                ak = (1, tuple(argy))
                hash(ak)
            except TypeError:
                ak = (2, json.dumps(argy, ensure_ascii=False, sort_keys=True,
                                    separators=(",", ":")))
            memo = (id(sdelka), ak)
            zap = _МЕМО.get(memo)
            if zap is not None:
                dvm._топливо += zap[-1]
                if dvm._топливо > dvm._ТОПЛИВО_ЛИМИТ:
                    raise dvm.DealOtkaz(
                        "топливо",
                        "расчёт израсходовал %d шагов тела — проверь границы "
                        "циклов" % dvm._ТОПЛИВО_ЛИМИТ)
                if zap[0] == "отказ":
                    raise dvm.DealOtkaz(zap[1], zap[2])
                return zap[1]
    do = dvm._топливо
    try:
        rez = basa(sdelka, argy, sdelki)
    except dvm.DealOtkaz as otk:
        if memo is not None and otk.imya not in ("топливо", "глубина"):
            _МЕМО[memo] = ("отказ", otk.imya, str(otk), dvm._топливо - do)
        raise
    if memo is not None:
        _МЕМО[memo] = ("знач", rez, dvm._топливо - do)
    return rez


def sbros():
    """Сброс кэшей (для проб: границы процессов и так изолируют)."""
    _МЕМО.clear()
    _ЧИСТ.clear()
