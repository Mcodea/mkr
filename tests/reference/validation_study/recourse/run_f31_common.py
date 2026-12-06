"""F31 (protocole-correction-biais-profil-bruit-F31.md, figé avant ce code) : politiques des bancs F31a (K0 = estimateur historique, "raw") et F31b (K1 = "marriott_pope").
Politiques adoptées de F28 (adopt_f28 : Bartlett, porte 1.2.0) + option du profil de bruit fixée par assertion et enregistrée dans chaque ligne.
Fonctions de niveau module (picklables par le multiprocessing) ; MODE est fixé par install() avant la création du pool (fork)."""
import run_f19 as f
import run_f28_common as common

MODE = None
_adopt_f28, _job_f28 = common.adopt_f28, common.job_f28


def adopt_f31():
    _adopt_f28()
    f.validation_gate.NOISE_AUTOCORRELATION = MODE
    assert MODE in ("raw", "marriott_pope") and f.validation_gate.NOISE_AUTOCORRELATION == MODE and f.validation_gate.VERSION in ("1.2.0", "1.3.0")


def job_f31(args):
    row = _job_f28(args)
    row.setdefault("policies", {})["noiseAutocorrelation"] = f.validation_gate.NOISE_AUTOCORRELATION
    return row


def install(mode):
    global MODE
    assert mode in ("raw", "marriott_pope")
    MODE = mode
    f.adopt = adopt_f31
    f.job = job_f31
