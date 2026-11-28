"""Étude de la variante « état initial estimé » (Ljung 1999, ch. 7) pour l'estimation de sortie ARX. NE MODIFIE PAS engine/arx.py : la fonction d'estimation est remplacée en mémoire.
Protocole pré-enregistré : docs/science/lot4/protocole-critere-arx-automatique.md (addendum 3). Graines neuves 5000-5199.
Usage : python -I arx_initial_state_study.py ZIP_S03 SORTIE.json [--tests]   (--tests : exécute aussi tous les tests du moteur avec la variante active)"""
import json, math, sys, unittest
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
from scipy.signal import lfilter, lfiltic

HERE = Path(__file__).resolve().parent
ENGINE = HERE.parents[2] / "engine"
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(ENGINE))
import arx, arx_criteria, arx_criteria_study as st, arx_gate_burnin_study as prev  # noqa: E402

SEEDS = range(5000, 5200)
ORIGINAL = getattr(arx, "output_error_fit_seeded", arx.output_error_fit)      # arx 1.1.0 : amorçage sur échantillons mesurés (conservé pour la comparaison)


def output_error_fit_initial_state(u, y, na, nb, nk, theta0):
    """Estimation de sortie avec l'état initial du filtre (zi) estimé avec les paramètres ; point de départ : amorçage actuel (échantillons mesurés)."""
    start = max(na, nk + nb - 1)
    n_theta = len(theta0)
    denominator0 = np.concatenate(([1.0], theta0[:na])); numerator0 = np.concatenate((np.zeros(nk), theta0[na:na + nb]))
    equilibrium0 = theta0[-1] / (1.0 + float(np.sum(theta0[:na])))
    y_past = (y[start - 1::-1][:na] - equilibrium0) if na else np.array([])
    x_past = u[start - 1::-1][:len(numerator0) - 1]
    zi0 = lfiltic(numerator0, denominator0, y_past, x_past)

    def simulation(params):
        theta, zi = params[:n_theta], params[n_theta:]
        a, b, d = theta[:na], theta[na:na + nb], theta[-1]
        total = 1.0 + float(np.sum(a))
        if abs(total) < 1e-12:
            return None
        out = lfilter(np.concatenate((np.zeros(nk), b)), np.concatenate(([1.0], a)), u[start:], zi=zi)[0] + d / total
        return out if np.all(np.isfinite(out)) and np.max(np.abs(out)) < 1e150 else None

    def residual(params):
        s = simulation(params)
        return np.full(len(y) - start, 1e6) if s is None else y[start:] - s

    x0 = np.concatenate((theta0, zi0))
    result = least_squares(residual, x0, method="lm", xtol=1e-12, ftol=1e-12, max_nfev=400 * len(x0))
    if not result.success and result.status <= 0:
        return None
    r = result.fun; dof = len(r) - len(x0)
    if dof <= 0:
        return None
    sigma2 = float(r @ r) / dof
    try:
        full = sigma2 * np.linalg.inv(result.jac.T @ result.jac)
    except np.linalg.LinAlgError:
        return None
    return result.x[:n_theta], full[:n_theta, :n_theta], sigma2


def run_version(patched):
    arx.output_error_fit = output_error_fit_initial_state if patched else ORIGINAL
    table = {}
    for pop in ("P1", "P2", "P3", "P4"):
        for sigma in st.SIGMAS:
            k_auto = k_fixed = 0
            for seed in SEEDS:
                ut, yt, uv, yv = st.case(pop, seed, sigma)
                cands = st.candidates(ut, yt, uv, yv)
                k_fixed += st.accepted(cands, 0.10 * float(np.ptp(yv))); k_auto += st.accepted(cands, arx_criteria.maximum_rmse(yt, yv)[0])
            table[f"{pop}|{sigma}"] = dict(n=len(SEEDS), auto=st.cp(k_auto, len(SEEDS)), fixed10=st.cp(k_fixed, len(SEEDS)))
    return table


def run_engine_tests():
    arx.output_error_fit = output_error_fit_initial_state
    suite = unittest.defaultTestLoader.discover(str(ENGINE), pattern="test_*.py", top_level_dir=str(ENGINE))
    result = unittest.TextTestRunner(verbosity=0, stream=open("/dev/null", "w")).run(suite)
    return dict(tests=result.testsRun, failures=[str(t[0]) for t in result.failures], errors=[str(t[0]) for t in result.errors], skipped=len(result.skipped))


def main(zip_s03, out, with_tests):
    result = {}
    for name, patched in (("arx_1.1.0", False), ("variante_etat_initial", True)):
        result[name] = dict(table=run_version(patched), s03=prev.s03(zip_s03, 0.01))
    if with_tests:
        result["tests_moteur_avec_variante"] = run_engine_tests()
    arx.output_error_fit = ORIGINAL
    Path(out).write_text(json.dumps(result, indent=1, sort_keys=True))
    for name, d in result.items():
        if name.startswith("tests"): print(name, d); continue
        print(name, "S03:", [x["decision"] for x in d["s03"]])
        for key, e in d["table"].items(): print("  ", key, "auto %.3f" % e["auto"]["rate"], "fixe10 %.3f" % e["fixed10"]["rate"])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], "--tests" in sys.argv)
