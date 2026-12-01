"""Test indipendenti per il risolutore delle equazioni frazionarie (Priorità Alta V9)."""
from __future__ import annotations

import os
import sys
import unittest
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from Frazioni.risolutori import risolvi_equazione_fratta
from Motore import equazioni
from Motore.protocolli import protocollo_frazionaria


class TestEquazioniFratteV9(unittest.TestCase):
    def test_caso_a_radici_irrazionali(self) -> None:
        esito = risolvi_equazione_fratta("(x^2-2)/(x+1)=0")
        self.assertEqual(esito.stato, "multiple")
        self.assertEqual(esito.condizioni, ("x≠-1",))
        testi = [str(s) for s in esito.soluzioni]
        self.assertEqual(testi, ["-√2", "√2"])
        self.assertTrue(all(esito.verifiche.values()))

    def test_caso_b_misto_razionale_e_irrazionale(self) -> None:
        esito = risolvi_equazione_fratta("(x^3-2*x)/(x+1)=0")
        self.assertEqual(esito.stato, "multiple")
        self.assertEqual(esito.condizioni, ("x≠-1",))
        testi = [str(s) for s in esito.soluzioni]
        self.assertEqual(testi, ["-√2", "0", "√2"])
        self.assertTrue(all(esito.verifiche.values()))

    def test_caso_c_identita_nel_dominio_e_protocollo(self) -> None:
        esito = risolvi_equazione_fratta("0/(x-1)=0")
        self.assertEqual(esito.stato, "ammissibili")
        self.assertEqual(esito.condizioni, ("x≠1",))
        eq = equazioni.da_testo("0/(x-1)=0")
        prot = protocollo_frazionaria(eq)
        testo_completo = " ".join(p.descrizione for p in prot.passaggi).lower()
        self.assertNotIn("nessuna soluzione ammissibile", testo_completo)
        self.assertTrue(any("ℝ" in s or "ammissibili" in s for s in prot.soluzioni))

    def test_impossibile_reale_vs_non_risolvibile(self) -> None:
        imp = risolvi_equazione_fratta("(x^2+1)/(x-1)=0")
        self.assertEqual(imp.stato, "impossibile")
        self.assertEqual(imp.soluzioni, [])

        non_ris = risolvi_equazione_fratta("(x^3-2)/(x-1)=0")
        self.assertEqual(non_ris.stato, "non_risolvibile")

    def test_denominatore_identicamente_nullo(self) -> None:
        from Frazioni.frazione import FrazioneAlgebrica
        esito = risolvi_equazione_fratta("1/0=0")
        self.assertEqual(esito.stato, "non_valida")
        self.assertIn("denominatore identicamente nullo", " ".join(esito.note).lower())
        with self.assertRaises(ZeroDivisionError):
            FrazioneAlgebrica.da_testo("x", "x-x")

    def test_esclusione_radice_irrazionale_dal_dominio(self) -> None:
        esito = risolvi_equazione_fratta("(x^2-2)/(x^2-2)=1")
        self.assertEqual(esito.stato, "ammissibili")
        esito_imp = risolvi_equazione_fratta("(x^2-2)/(x^2-2)=0")
        self.assertEqual(esito_imp.stato, "impossibile")
        esito3 = risolvi_equazione_fratta("((x^2-2)*(x-1))/(x^2-2)=0")
        self.assertEqual(esito3.soluzioni, [Fraction(1)])


if __name__ == "__main__":
    unittest.main(verbosity=2)
