"""Prüft die bereinigten Transaktionen aus Notebook 02 vor der Auswertung."""
import argparse
import json
from pathlib import Path

import pandas as pd

CSV = Path(__file__).resolve().parents[1] / "data/processed/online_retail_clean.csv"
FELDER = ["Invoice", "StockCode", "Description", "Quantity", "InvoiceDate",
          "Price", "Customer ID", "Country", "is_cancellation", "Revenue"]


def analysieren(df):
    if df.empty:
        raise ValueError("Keine Transaktionen vorhanden.")
    daten = df[FELDER].copy()
    if daten.isna().any().any():
        raise ValueError("Fehlende Werte in den Prüffeldern.")
    for feld in ["Invoice", "Customer ID", "StockCode"]:
        if daten[feld].astype(str).str.strip().eq("").any():
            raise ValueError(f"Leerer Schlüssel in {feld}.")
    for feld in ["Price", "Revenue", "Quantity"]:
        daten[feld] = pd.to_numeric(daten[feld], errors="raise")
        if daten[feld].isin([float("inf"), float("-inf")]).any():
            raise ValueError(f"Unendlicher Wert in {feld}.")
    daten["InvoiceDate"] = pd.to_datetime(daten["InvoiceDate"], format="ISO8601", errors="raise")
    storno = daten["Invoice"].astype(str).str.startswith("C")
    delta = daten["Revenue"] - daten["Price"] * daten["Quantity"]
    fehler = {
        "Exakte Dubletten": int(daten.duplicated().sum()),
        "Negative Preise": int((daten["Price"] < 0).sum()),
        "Falsche Stornokennzeichen": int((storno != daten["is_cancellation"]).sum()),
        "Falsches Mengenvorzeichen": int(((daten["Quantity"] < 0) != storno).sum()),
        "Umsatzabweichungen": int((delta.abs() > 0.000001).sum()),
        "Belege mit mehreren Kunden": int(
            (daten.groupby("Invoice")["Customer ID"].nunique() > 1).sum()),
    }
    if any(fehler.values()):
        raise ValueError(json.dumps(fehler, ensure_ascii=False))
    kauf = daten.loc[~storno]
    if kauf.empty:
        raise ValueError("Keine Käufe vorhanden.")
    anzahl = kauf.groupby("Customer ID")["Invoice"].nunique()
    # Ein Kunde zählt je Monat höchstens einmal. Der letzte Monat ist unvollständig.
    monate = kauf["InvoiceDate"].dt.to_period("M")
    erster = monate.groupby(kauf["Customer ID"]).transform("min")
    geeignet = erster + 1 < daten["InvoiceDate"].max().to_period("M")
    basis = kauf.loc[geeignet, "Customer ID"].nunique()
    rueckkehr = kauf.loc[geeignet & (monate == erster + 1), "Customer ID"].nunique()
    return {
        "zeilen": len(daten), "kontrollen": fehler, "stornozeilen": int(storno.sum()),
        "bestellungen": kauf["Invoice"].nunique(), "kaeufer": len(anzahl),
        "genau_eine_bestellung": int((anzahl == 1).sum()),
        "mehrfachkaeufer": int((anzahl > 1).sum()),
        "mehrfach_prozent": round(100 * int((anzahl > 1).sum()) / len(anzahl), 1),
        "mit_vollem_folgemonat": basis, "im_folgemonat_aktiv": rueckkehr,
        "folgemonat_prozent": round(100 * rueckkehr / basis, 1) if basis else None,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, nargs="?", default=CSV)
    args = parser.parse_args()
    try:
        daten = pd.read_csv(args.csv, dtype={"Invoice": str, "StockCode": str,
                                            "Customer ID": str}, low_memory=False)
        print(json.dumps(analysieren(daten), indent=2, ensure_ascii=False))
    except (OSError, KeyError, ValueError, TypeError) as fehler:
        parser.exit(1, f"Prüfung abgebrochen. {fehler}\n")
