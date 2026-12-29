"""Versionsmuster aus fremden Update-Dateien (targetplatform/@version, z. B. "5\\.[0-4]" oder "((4\\.4)|(5\\.[0-9]))") sicher vergleichen.

Das Muster kommt von einem fremden Server. Der normale Regex-Vergleich von Python springt bei verschachtelten Wiederholungen beliebig oft zurück
und könnte das Programm minutenlang anhalten. Dieser Vergleich verfolgt stattdessen alle möglichen Textstellen gleichzeitig (ohne Zurückspringen)
und versteht nur, was in Versionsmustern vorkommt: Zeichen, ".", \\d \\w \\s, [..], Gruppen, |, * + ? {m,n}, ^ und $."""
from __future__ import annotations

import re
from typing import Any, Callable, FrozenSet, List, Tuple

MAX_PATTERN = 300
MAX_TEXT = 40
MAX_REPEAT = 40
MAX_DEPTH = 20
MAX_STEPS = 50_000
Pos = FrozenSet[int]


class Unklar(Exception):
    """Muster nicht unterstützt oder zu aufwendig."""


_KLASSEN = {"d": str.isdigit, "w": lambda c: c.isalnum() or c == "_", "s": str.isspace}


class _Leser:
    def __init__(self, p: str):
        self.p, self.i, self.tiefe = p, 0, 0

    def sieh(self) -> str:
        return self.p[self.i] if self.i < len(self.p) else ""

    def nimm(self) -> str:
        c = self.sieh()
        if not c:
            raise Unklar()
        self.i += 1
        return c

    def oder(self) -> Any:
        self.tiefe += 1
        if self.tiefe > MAX_DEPTH:
            raise Unklar()
        zweige = [self.folge()]
        while self.sieh() == "|":
            self.i += 1
            zweige.append(self.folge())
        self.tiefe -= 1
        return ("oder", zweige)

    def folge(self) -> Any:
        teile: List[Any] = []
        while self.sieh() not in ("", "|", ")"):
            teile.append(self.wieder(self.atom()))
        return ("folge", teile)

    def wieder(self, a: Any) -> Any:
        c = self.sieh()
        if c in ("*", "+", "?") and c:
            self.i += 1
            lo, hi = {"*": (0, -1), "+": (1, -1), "?": (0, 1)}[c]
        else:
            m = re.compile(r"\{([0-9]{1,3})(,?)([0-9]{0,3})\}").match(self.p, self.i)
            if not m:
                if c == "{":
                    raise Unklar()
                return a
            self.i = m.end()
            lo = int(m.group(1))
            hi = int(m.group(3)) if m.group(3) else -1 if m.group(2) else lo
            if max(lo, hi) > MAX_REPEAT or -1 < hi < lo:
                raise Unklar()
        if self.sieh() == "?":                          # "genügsam": für ja/nein ohne Bedeutung
            self.i += 1
        if self.sieh() in ("*", "+", "?", "{") and self.sieh():
            raise Unklar()
        return ("mal", a, lo, hi)

    def flucht(self) -> Callable[[str], bool]:
        c = self.nimm()
        if c in _KLASSEN:
            return _KLASSEN[c]
        if c.lower() in _KLASSEN:
            f = _KLASSEN[c.lower()]
            return lambda x: not f(x)
        if c.isalnum():
            raise Unklar()
        return lambda x: x == c

    def atom(self) -> Any:
        c = self.nimm()
        if c == "(":
            if self.sieh() == "?":
                self.i += 1
                if self.nimm() != ":":
                    raise Unklar()
            a = self.oder()
            if self.nimm() != ")":
                raise Unklar()
            return a
        if c == "[":
            return ("zeichen", self.menge())
        if c == ".":
            return ("zeichen", lambda x: x != "\n")
        if c == "\\":
            return ("zeichen", self.flucht())
        if c in "^$":
            return ("rand", c)
        if c in "*+?{":
            raise Unklar()
        return ("zeichen", lambda x: x == c)

    def menge(self) -> Callable[[str], bool]:
        nicht = self.sieh() == "^"
        if nicht:
            self.i += 1
        tests: List[Callable[[str], bool]] = []
        while True:
            c = self.nimm()
            if c == "]" and tests:
                break
            if c == "\\":
                tests.append(self.flucht())
                continue
            if self.sieh() == "-" and self.p[self.i + 1:self.i + 2] not in ("", "]"):
                self.i += 1
                b = self.nimm()
                if b == "\\" or b < c:
                    raise Unklar()
                tests.append(lambda x, a=c, b=b: a <= x <= b)
            else:
                tests.append(lambda x, a=c: x == a)
        return lambda x: any(t(x) for t in tests) != nicht


class _Lauf:
    def __init__(self, text: str):
        self.t, self.schritte = text, 0

    def geh(self, k: Tuple[Any, ...], pos: Pos) -> Pos:
        """Alle Stellen, an denen der Baustein k enden kann, wenn er an einer der Stellen pos beginnt."""
        self.schritte += 1 + len(pos)
        if self.schritte > MAX_STEPS:
            raise Unklar()
        if not pos:
            return pos
        art = k[0]
        if art == "zeichen":
            return frozenset(p + 1 for p in pos if p < len(self.t) and k[1](self.t[p]))
        if art == "rand":
            return pos & frozenset((0,) if k[1] == "^" else (len(self.t),))
        if art == "folge":
            for teil in k[1]:
                pos = self.geh(teil, pos)
            return pos
        if art == "oder":
            return frozenset().union(*(self.geh(z, pos) for z in k[1]))
        _, a, lo, hi = k
        for _ in range(lo):
            pos = self.geh(a, pos)
        alle, neu, n = pos, pos, lo
        while neu and (hi < 0 or n < hi):
            neu = self.geh(a, neu) - alle
            alle, n = alle | neu, n + 1
        return alle


def passt(muster: str, text: str) -> bool:
    """Wie bool(re.search(muster, text)) für Versionsmuster. Nicht unterstützte oder zu aufwendige Muster passen nie."""
    if len(muster) > MAX_PATTERN or len(text) > MAX_TEXT:
        return False
    try:
        leser = _Leser(muster)
        baum = leser.oder()
        if leser.sieh():
            return False
        return bool(_Lauf(text).geh(baum, frozenset(range(len(text) + 1))))
    except Unklar:
        return False
