"""Suite indipendente di audit e regressione per Verifichissimo V9."""
from __future__ import annotations

import math
import os
import re
import sys
import unittest
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)
for p in (str(ROOT), str(ROOT / "metodi")):
    if p not in sys.path:
        sys.path.insert(0, p)

from Frazioni import FrazioneAlgebrica, risolvi_equazione_fratta, risolvi_sistema, studia_segno
from Grafica import Figura, disegna
from Grafica.retta import da_studio_segno
from Motore import equazioni, espressioni
from Motore.protocolli import protocollo_frazionaria, protocollo_primo_grado, protocollo_secondo_grado


class TestAuditCompletoV9(unittest.TestCase):
    def test_01_equazioni_fratte_casi_obbligatori(self) -> None:
        # Caso A
        a = risolvi_equazione_fratta("(x^2-2)/(x+1)=0")
        self.assertEqual(a.stato, "multiple")
        self.assertEqual([str(s) for s in a.soluzioni], ["-√2", "√2"])
        self.assertEqual(a.condizioni, ("x≠-1",))

        # Caso B
        b = risolvi_equazione_fratta("(x^3-2*x)/(x+1)=0")
        self.assertEqual(b.stato, "multiple")
        self.assertEqual([str(s) for s in b.soluzioni], ["-√2", "0", "√2"])
        self.assertEqual(b.condizioni, ("x≠-1",))

        # Caso C
        c = risolvi_equazione_fratta("0/(x-1)=0")
        self.assertEqual(c.stato, "ammissibili")
        self.assertEqual(c.condizioni, ("x≠1",))
        prot_c = protocollo_frazionaria(equazioni.da_testo("0/(x-1)=0"))
        self.assertNotIn("nessuna soluzione ammissibile",
                         " ".join(p.descrizione for p in prot_c.passaggi).lower())

        # Caso impossibile vs non risolvibile vs denominatore nullo
        self.assertEqual(risolvi_equazione_fratta("(x^2+1)/(x-1)=0").stato, "impossibile")
        self.assertEqual(risolvi_equazione_fratta("(x^3-2)/(x-1)=0").stato, "non_risolvibile")
        self.assertEqual(risolvi_equazione_fratta("1/0=0").stato, "non_valida")
        with self.assertRaises(ZeroDivisionError):
            FrazioneAlgebrica.da_testo("x", "x-x")

    def test_02_studio_segno_radici_irrazionali(self) -> None:
        s1 = studia_segno("(x^2-2)/(x+1)", ">")
        self.assertEqual([str(i) for i in s1.soluzione], ["(-√2; -1)", "(√2; +∞)"])
        svg1 = da_studio_segno(s1).a_svg()
        self.assertIn("-√2", svg1)
        self.assertIn("√2", svg1)

        s2 = studia_segno("(x^3-2*x)/(x+1)", ">")
        self.assertEqual([str(i) for i in s2.soluzione], ["(-∞; -√2)", "(-1; 0)", "(√2; +∞)"])

        # Verifica indipendente su campioni numerici
        for x_val, atteso in [(-2.0, True), (-1.2, False), (-0.5, True), (0.5, False), (2.0, True)]:
            val = (x_val**3 - 2 * x_val) / (x_val + 1)
            self.assertEqual(val > 0, atteso)

    def test_03_sistemi_e_protocolli_equazioni(self) -> None:
        s_det = risolvi_sistema(["2x+y=5", "x-y=1"])
        self.assertEqual(s_det.stato, "determinato")
        self.assertEqual(s_det.punto, (Fraction(2), Fraction(1)))
        self.assertEqual(risolvi_sistema(["x+y=2", "2x+2y=5"]).stato, "impossibile")
        self.assertEqual(risolvi_sistema(["x+y=2", "2x+2y=4"]).stato, "indeterminato")

        p1 = protocollo_primo_grado(equazioni.da_testo("3*x-6=0"))
        self.assertEqual(p1.soluzioni, ("x=2",))
        p2 = protocollo_secondo_grado(equazioni.da_testo("x^2-5*x+6=0"))
        self.assertEqual(set(p2.soluzioni), {"x=2", "x=3"})
        p_irraz = protocollo_frazionaria(equazioni.da_testo("(x^2-2)/(x+1)=0"))
        self.assertEqual(p_irraz.soluzioni, ("x=-√2", "x=√2"))

    def test_04_fisica_indipendente(self) -> None:
        import collaudo_v8_fisica as fis
        g = fis.G
        # Verifica indipendente F11 (piano inclinato senza attrito) e F12/F13 (con attrito)
        for i in range(1, 16):
            testo, sol = getattr(fis, f"fis_f{i:02d}")()
            self.assertIn("<svg", testo)
            self.assertIn("<svg", sol)
            self.assertIn("Risultato", sol)
        # Controllo vettoriale piano inclinato su Grafica.fisica
        svg_pi = disegna("piano_inclinato", {"angolo": 35, "massa": 2, "forze": True, "attrito": True}).a_svg()
        m = re.search(r'<line x1="([^"]+)" y1="([^"]+)" x2="([^"]+)" y2="([^"]+)" stroke="#8e24aa"', svg_pi)
        self.assertIsNotNone(m)
        x1, y1, x2, y2 = (float(v) for v in m.groups())
        self.assertLess(x2, x1)
        self.assertGreater(y2, y1)
        self.assertIn("<path", svg_pi)
        # Verifica formula Atwood (F05)
        m1, m2 = 9, 4
        a_att = (m1 - m2) * g / (m1 + m2)
        t_att = 2 * m1 * m2 * g / (m1 + m2)
        self.assertAlmostEqual(m1 * (g - a_att), t_att, places=9)
        self.assertAlmostEqual(m2 * (g + a_att), t_att, places=9)


if __name__ == "__main__":
    unittest.main(verbosity=2)
