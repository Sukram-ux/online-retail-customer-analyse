import unittest

import pandas as pd

from kundencheck import analysieren, FELDER


def beispiel():
    return pd.DataFrame([
        ("1", "A", "Buch", 2, "2011-01-03", 2, "a", "DE", False, 4.0),
        ("1", "B", "Heft", 1, "2011-01-03", 3, "a", "DE", False, 3),
        ("2", "A", "Buch", 1, "2011-01-31", 2, "a", "DE", False, 2),
        ("3", "A", "Buch", 1, "2011-01-10", 2, "b", "DE", False, 2),
        ("4", "A", "Buch", 1, "2011-02-10", 2, "b", "DE", False, 2),
        ("C5", "A", "Buch", -1, "2011-02-16", 2, "c", "DE", True, -2),
        ("6", "B", "Heft", 1, "2011-02-16", 3, "d", "DE", False, 3),
        ("7", "B", "Heft", 1, "2011-03-01", 3, "d", "DE", False, 3),
    ], columns=FELDER)


class Kundencheck(unittest.TestCase):
    def test_bestellungen_und_folgemonat(self):
        r = analysieren(beispiel())
        self.assertEqual((r["bestellungen"], r["kaeufer"], r["mehrfachkaeufer"]), (6, 3, 3))
        self.assertEqual((r["mit_vollem_folgemonat"], r["im_folgemonat_aktiv"]), (2, 1))
        self.assertEqual(r["folgemonat_prozent"], 50.0)

    def test_zwei_positionen_sind_ein_kauf(self):
        r = analysieren(beispiel().iloc[:2])
        self.assertEqual(r["genau_eine_bestellung"], 1)
        self.assertIsNone(r["folgemonat_prozent"])

    def test_datenfehler(self):
        for feld, wert in [("Customer ID", "b"), ("StockCode", " "), ("Price", -2),
                           ("Quantity", -1), ("is_cancellation", True), ("Revenue", 4.01),
                           ("InvoiceDate", "2011-02-31"), ("Customer ID", None)]:
            with self.subTest(feld=feld):
                df = beispiel()
                df.loc[0, feld] = wert
                with self.assertRaises(ValueError):
                    analysieren(df)

    def test_leer_doppelt_oder_nur_stornos(self):
        df = beispiel()
        for daten in [df.iloc[:0], pd.concat([df, df], ignore_index=True), df.iloc[[5]]]:
            with self.assertRaises(ValueError):
                analysieren(daten)
