"""F27 (protocole-porte-residus-bruit-colore-F27.md, figé avant ce code) : porte G1 (actuelle) contre G2 (variance de Bartlett du test de corrélation des résidus), bruit blanc et AR(1) 0,9, même plante.
Le moteur n'est pas modifié : G2 = patch de validation_gate.residuals_exceed_noise dans ce banc. Contrat d'infrastructure de run_f19."""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import run_f26 as g  # noqa: E402

f = g.f
f.START, f.COUNT = 89000, 150
vg = f.validation_gate
_g1 = vg.residuals_exceed_noise


def _g2(lag, samples, noise):
    """G2 : variance de Bartlett de atanh(r1) sous AR(1) : (1/(n-3) + 1/(m-3)) / (1 - rho^2) ; identique à G1 pour rho = 0."""
    rho = min(max(noise["lagOne"], -0.999), 0.999)
    r = min(max(lag, -0.999), 0.999)
    if samples <= 3 or noise["samples"] <= 3:
        return True
    return math.atanh(r) - math.atanh(rho) > vg.Z_ONE_SIDED_99 * math.sqrt((1.0 / (samples - 3) + 1.0 / (noise["samples"] - 3)) / (1.0 - rho * rho))


def run_case(family, length, snr, index):
    row = dict(family=family, length=length, snr=snr, index=index)
    try:
        for name, phi in g.NOISES:
            for arm, gate in (("G1", _g1), ("G2", _g2)):
                vg.residuals_exceed_noise = gate
                row[f"{name}_{arm}"] = g.one(family, length, snr, phi, index)
    finally:
        vg.residuals_exceed_noise = _g1
    return row


f.run_case = run_case

if __name__ == "__main__":
    f.main()
