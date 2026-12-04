"""F24 (protocole-compromis-par-objectif-F24.md, figé avant ce code) : chaîne de production de run_f19 (inchangée) ; l'étape de recommandation est répétée pour les trois objectifs
(`recommend.OBJECTIVES`) sur le même modèle identifié. I1/I2 x SNR {20,50} x L {2,3,5,8}, bruit blanc, indices 86000-86199. Usage : python run_f24.py --out f24.jsonl [options de run_f19]"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import run_f19  # noqa: E402  (ajoute `engine` au chemin d'import)
import fitness  # noqa: E402
import recommend  # noqa: E402
import run_factorial as rf  # noqa: E402

run_f19.START, run_f19.COUNT = 86000, 200


def one_objective(objective, selected, report, swapped, ts, plant, horizon):
    """Même logique que `run_f19.p1`, avec l'objectif de l'utilisateur transmis à l'évaluation d'aptitude et au réglage (API de production)."""
    assessment = fitness.assess(selected, report, [], ts, objective=objective, swapped=swapped, estimate_compatible=True)
    entry = dict(selected=selected, state=assessment["state"], estimatedVariation=assessment.get("estimatedVariation"), reason=assessment.get("reason"), estimationFailure=assessment.get("estimationFailure"))
    if assessment["state"] != "compatible":
        entry["outcome"] = "refused"
        return entry
    variation = assessment.get("estimatedVariation")
    try:
        plan = recommend.calculate(fitness.guided_payload(selected, report, ts, variation, objective))
    except (ValueError, KeyError, TypeError) as error:
        entry.update(outcome="tuning_refused", reason=f"exception:{type(error).__name__}:{error}")
        return entry
    if plan.get("decision") != "recommended":
        entry.update(outcome="tuning_refused", reason=",".join(plan.get("reasons") or []))
        return entry
    chosen = plan["recommendation"]
    entry.update(outcome="recommended", robust=assessment.get("estimationFailure") is None and variation is not None, responseSeconds=chosen["responseSeconds"], **rf.evaluate(plant, ts, chosen["controller"], horizon))
    return entry


def p1_by_objective(selected, report, swapped, ts, plant, horizon):
    by = {o: one_objective(o, selected, report, swapped, ts, plant, horizon) for o in recommend.OBJECTIVES}
    return dict(selected=selected, outcome=by["balanced"]["outcome"], byObjective=by)


run_f19.p1 = p1_by_objective

if __name__ == "__main__":
    run_f19.main()
