"""Czyta tekst skopiowany ze strony Fortuny i zamienia go na listę meczów."""
import re
from datetime import date, datetime, time, timedelta

DATA_RE = re.compile(
    r"^(?:(dzisiaj|jutro)|(?:pon|wt|śr|czw|pt|sob|niedz)\.,? (\d{1,2}\.\d{1,2}\.\d{4}),?) (\d{1,2}:\d{2})$",
    re.IGNORECASE,
)
# Zamiast daty trwający mecz ma np. "1. poł. - 37m" albo "Przerwa".
NA_ZYWO_RE = re.compile(
    r"^(?:[12]\. ?poł\. ?[-–] ?\d{1,3}(?:\+\d+)? ?(?:m|min|')?|przerwa)$",
    re.IGNORECASE,
)
KURS_RE = re.compile(r"^\d+\.\d{2}$")
POMIJANE = {"BB", "90:00", "LIVE", "TV", "S"}


def _termin(m: re.Match, dzien_pobrania: date) -> datetime:
    slowo, data_txt, godzina = m.groups()
    if slowo:
        dzien = dzien_pobrania + timedelta(days=1 if slowo.lower() == "jutro" else 0)
    else:
        dzien = datetime.strptime(data_txt, "%d.%m.%Y").date()
    return datetime.combine(dzien, time.fromisoformat(godzina.zfill(5)))


def _kursy(blok: list[str], naglowek: str, etykiety: list[str]) -> list[float | None]:
    """Kursy z jednego rynku: po nagłówku idą pary etykieta, kurs."""
    wynik: list[float | None] = [None] * len(etykiety)
    if naglowek not in blok:
        return wynik
    i = blok.index(naglowek) + 1
    for nr, etykieta in enumerate(etykiety):
        if i + 1 < len(blok) and blok[i] == etykieta and KURS_RE.match(blok[i + 1]):
            wynik[nr] = float(blok[i + 1])
            i += 2
    return wynik


def parsuj(tekst: str, dzien_pobrania: date) -> list[dict]:
    linie = [l.strip() for l in tekst.splitlines() if l.strip()]
    starty = [i for i, l in enumerate(linie) if DATA_RE.match(l) or NA_ZYWO_RE.match(l)]
    mecze, liga, ostatnia_druzyna = [], "", -1

    for nr, start in enumerate(starty):
        # Nagłówek ligi to nazwa powtórzona dwa razy tuż przed datą.
        # Po meczu bez kursów powtórzona jest tam nazwa gościa, a nie ligi.
        if start >= 2 and linie[start - 1] == linie[start - 2] and start - 1 != ostatnia_druzyna:
            liga = linie[start - 1]

        koniec = starty[nr + 1] if nr + 1 < len(starty) else len(linie)
        pozycje = [i for i in range(start + 1, koniec) if linie[i] not in POMIJANE]
        blok = [linie[i] for i in pozycje]

        # Nazwa drużyny z herbem występuje dwa razy, bez herbu tylko raz.
        druzyny, n = [], 0
        while n < len(blok) and len(druzyny) < 2:
            druzyny.append(blok[n])
            ostatnia_druzyna = pozycje[n]
            if n + 1 < len(blok) and blok[n + 1] == blok[n]:
                ostatnia_druzyna = pozycje[n + 1]
                n += 1
            n += 1
        if len(druzyny) < 2:
            continue
        gosp, gosc = druzyny
        # Trwający mecz wyznacza granicę i ligę, ale nie trafia do tabeli.
        if NA_ZYWO_RE.match(linie[start]):
            continue

        k1, kx, k2 = _kursy(blok, "Wynik meczu", [gosp, "Remis", gosc])
        k1x, k12, kx2 = _kursy(blok, "Mecz: dwójtyp", ["10", "12", "02"])
        btts_tak, btts_nie = _kursy(blok, "Mecz: obie drużyny strzelą gola", ["Tak", "Nie"])

        termin = _termin(DATA_RE.match(linie[start]), dzien_pobrania)
        mecze.append({
            "Liga": liga,
            "Data": termin.date(),
            "Godzina": termin.strftime("%H:%M"),
            "Gospodarz": gosp,
            "Gość": gosc,
            "1": k1, "X": kx, "2": k2,
            "1X": k1x, "12": k12, "X2": kx2,
            "BTTS tak": btts_tak, "BTTS nie": btts_nie,
        })
    return mecze
