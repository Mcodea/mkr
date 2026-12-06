"""F28 (protocole-integration-porte-bartlett-F28.md, figé avant ce code) : garde-fou des politiques des bancs F28.
L'import de run_factorial installe les politiques HISTORIQUES (dont RESIDUAL_VARIANCE = "fisher") ; les bancs F28 doivent s'exécuter sous les politiques ADOPTÉES du moteur
(effective_dof, résidus sensibles au bruit, variance de Bartlett), vérifiées par assertion et enregistrées dans chaque ligne."""
import run_f19 as f

_adopt, _job = f.adopt, f.job


def adopt_f28():
    _adopt()
    vg = f.validation_gate
    vg.RESIDUAL_VARIANCE = "bartlett"
    vg.NOISE_AUTOCORRELATION = "raw"            # F28 a été exécuté avec l'estimateur historique (K1 adopté ensuite en 1.3.0)
    assert f.fopdt.COLORED_NOISE_POLICY == "effective_dof" and vg.NOISE_AWARE_RESIDUALS is True and vg.RESIDUAL_VARIANCE == "bartlett" and vg.VERSION in ("1.2.0", "1.3.0")


def job_f28(args):
    row = _job(args)
    row.setdefault("policies", {})["residualVariance"] = f.validation_gate.RESIDUAL_VARIANCE
    row["gateVersion"] = f.validation_gate.VERSION
    return row


def install():
    f.adopt = adopt_f28
    f.job = job_f28
