"""Zapis tabeli do pliku Excel w pamięci."""
from io import BytesIO

import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter


def do_excela(df: pd.DataFrame) -> bytes:
    bufor = BytesIO()
    with pd.ExcelWriter(bufor, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Mecze")
        ws = writer.sheets["Mecze"]

        for komorka in ws[1]:
            komorka.font = Font(bold=True, color="FFFFFF")
            komorka.fill = PatternFill("solid", fgColor="1F5C45")
            komorka.alignment = Alignment(horizontal="center")

        for nr, nazwa in enumerate(df.columns, start=1):
            litera = get_column_letter(nr)
            dlugosc = max([len(str(nazwa))] + [len(str(v)) for v in df[nazwa]])
            ws.column_dimensions[litera].width = min(max(dlugosc + 3, 9), 40)
            format_liczby = None
            if nazwa == "Data":
                format_liczby = "DD.MM.YYYY"
            elif pd.api.types.is_float_dtype(df[nazwa]):
                format_liczby = "0.00"
            if format_liczby:
                for komorka in ws[litera][1:]:
                    komorka.number_format = format_liczby

        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions
    return bufor.getvalue()
