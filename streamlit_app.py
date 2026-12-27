"""Tabela meczów i kursów Fortuny: filtrowanie, sortowanie, pobieranie do Excela."""
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

from eksport import do_excela
from fortuna_parser import parsuj

PLIK_DOMYSLNY = Path(__file__).parent / "fortuna.txt"
KURSY = ["1", "X", "2", "1X", "12", "X2", "BTTS tak", "BTTS nie"]

st.set_page_config(page_title="Kursy Fortuny", page_icon="⚽", layout="wide")


@st.cache_data
def wczytaj(tresc: bytes, dzien_pobrania) -> pd.DataFrame:
    df = pd.DataFrame(parsuj(tresc.decode("utf-8-sig", errors="replace"), dzien_pobrania))
    if not df.empty:
        df[KURSY] = df[KURSY].astype(float)
    return df


st.title("Kursy Fortuny")

with st.sidebar:
    st.header("Dane")
    plik = st.file_uploader("Plik ze stroną Fortuny (.txt)", type="txt")
    dzien = st.date_input(
        "Dzień skopiowania strony",
        datetime.now(ZoneInfo("Europe/Warsaw")).date(),
        format="DD.MM.YYYY",
        help="Na tej podstawie liczone są daty „dzisiaj” i „jutro”.",
    )

if plik is not None:
    tresc = plik.getvalue()
elif PLIK_DOMYSLNY.exists():
    tresc = PLIK_DOMYSLNY.read_bytes()
else:
    st.info("Wgraj plik fortuna.txt w panelu po lewej stronie.")
    st.stop()

df = wczytaj(tresc, dzien)
if df.empty:
    st.warning("W pliku nie ma meczów. Skopiuj całą stronę z ofertą i wgraj ją ponownie.")
    st.stop()

# Trwające mecze pomija parser. Plik mógł się zestarzeć, więc sprawdzamy też godzinę.
teraz = datetime.now(ZoneInfo("Europe/Warsaw")).replace(tzinfo=None)
if st.sidebar.checkbox("Ukryj też mecze po godzinie rozpoczęcia", value=True):
    start = pd.to_datetime(df["Data"].astype(str) + " " + df["Godzina"])
    df = df[start > teraz]
if df.empty:
    st.warning("Wszystkie mecze z pliku już się zaczęły. Wgraj nowszą stronę z ofertą.")
    st.stop()

with st.sidebar:
    st.header("Filtry")
    ligi = st.multiselect("Liga", sorted(df["Liga"].unique()), placeholder="Wszystkie")
    szukaj = st.text_input("Drużyna", placeholder="np. Arsenal")
    zakres = st.date_input(
        "Zakres dat",
        (df["Data"].min(), df["Data"].max()),
        format="DD.MM.YYYY",
    )
    tylko_z_kursami = st.checkbox("Tylko mecze z kursami 1X2", value=True)

    rynek = st.selectbox("Filtruj po kursie", ["(bez filtra)"] + KURSY)
    od = do = None
    if rynek != "(bez filtra)":
        lewa, prawa = st.columns(2)
        od = lewa.number_input("Od", 1.0, 1000.0, 1.0, 0.05)
        do = prawa.number_input("Do", 1.0, 1000.0, 1000.0, 0.05)

    st.header("Sortowanie")
    sortuj = st.selectbox("Sortuj według", ["Data"] + [k for k in df.columns if k != "Data"])
    malejaco = st.toggle("Malejąco")

wynik = df
if ligi:
    wynik = wynik[wynik["Liga"].isin(ligi)]
if szukaj.strip():
    fraza = szukaj.strip()
    wynik = wynik[
        wynik["Gospodarz"].str.contains(fraza, case=False, regex=False)
        | wynik["Gość"].str.contains(fraza, case=False, regex=False)
    ]
if len(zakres) == 2:  # w trakcie wybierania jest tylko jedna data
    wynik = wynik[wynik["Data"].between(*zakres)]
if tylko_z_kursami:
    wynik = wynik.dropna(subset=["1", "X", "2"])
if od is not None:
    wynik = wynik[wynik[rynek].between(od, do)]

kolejnosc = [sortuj] + [k for k in ("Data", "Godzina") if k != sortuj]
rosnaco = [not malejaco] + [True] * (len(kolejnosc) - 1)
wynik = wynik.sort_values(kolejnosc, ascending=rosnaco, na_position="last")

st.caption(f"Mecze: {len(wynik)} z {len(df)}")

if wynik.empty:
    st.info("Żaden mecz nie pasuje do filtrów. Poszerz zakres dat lub kursów.")
    st.stop()

st.dataframe(
    wynik,
    hide_index=True,
    width="stretch",
    height=600,
    column_config={
        "Data": st.column_config.DateColumn(format="DD.MM.YYYY"),
        **{k: st.column_config.NumberColumn(format="%.2f") for k in KURSY},
    },
)

st.download_button(
    "Pobierz Excel",
    data=do_excela(wynik),
    file_name=f"mecze_{dzien:%Y-%m-%d}.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    type="primary",
)
