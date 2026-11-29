"""Diagnostic AUTOMATIQUE d'un signal enregistré : saturation, perte de capteur possible, cadence. Aucun seuil n'est saisi par l'utilisateur.

Règles (fixées AVANT l'évaluation sur les jeux B et C de S01 ; paramètres a priori, jamais ajustés sur ces données) :
  * SATURATION (v1.1.0, amendement docs/science/lot4/amendement-diagnostic-saturation-v1.1.md) — séjour d'au moins MIN_RUN échantillons consécutifs À UNE LIMITE PHYSIQUE
    CONNUE (valeur <= limite basse ou >= limite haute). Les limites sont, dans l'ordre : déclarées (`limits`), conventionnelles pour une unité « % » (0 et 100), sinon
    AUCUNE : le diagnostic le dit (`assessable` faux) et n'invente rien. La v1.0.0 prenait l'extremum OBSERVÉ pour la borne : un essai conçu (échelon, séquence
    pseudo-aléatoire) séjourne légitimement à ses niveaux extrêmes, d'où de fausses alertes (F-DIAG-1). MIN_RUN = 3 est le plus petit nombre qui distingue un plateau
    d'une répétition fortuite de deux valeurs quantifiées voisines. Le diagnostic rapporte les INTERVALLES et la part de temps à la limite : c'est à l'identification
    d'exclure ces fenêtres, pas à une règle globale de refus.
  * PERTE DE CAPTEUR POSSIBLE (signal mesuré) — échantillons exactement égaux au minimum observé (ou au maximum) qui sont atteints par un SAUT aberrant depuis
    leur voisin : score Z modifié de la différence > 3,5, seuil et statistique de Iglewicz & Hoaglin (1993), « How to detect and handle outliers », ASQC,
    fondés sur la médiane et la MAD (robustes). Un zéro réel au démarrage qui n'est pas atteint par un saut n'est pas signalé. C'est une SUSPICION : aucune valeur
    n'est supprimée ni remplacée.
  * CADENCE — horodatages dupliqués (fait, sans seuil) et dispersion des pas positifs : un horodatage dupliqué signifie que la résolution de l'horloge est plus
    grossière que l'échantillonnage réel (la période déduite des horodatages est alors fausse).
La sortie est descriptive et motivée ; elle ne modifie jamais les données.
"""
import math
from statistics import median

MIN_RUN = 3
ROBUST_Z = 3.5                       # Iglewicz & Hoaglin 1993
MAD_TO_SIGMA = 0.6745                # constante du Z modifié : 0,6745 (Iglewicz & Hoaglin)


def _runs(flags):
    """Intervalles [début, fin] (inclus) des True consécutifs."""
    out, start = [], None
    for i, f in enumerate(flags):
        if f and start is None:
            start = i
        elif not f and start is not None:
            out.append((start, i - 1)); start = None
    if start is not None:
        out.append((start, len(flags) - 1))
    return out


def conventional_limits(unit):
    """Limites physiques conventionnelles : 0 et 100 pour une unité en pour cent ; sinon inconnues."""
    return (0.0, 100.0) if isinstance(unit, str) and unit.strip() == "%" else None


def _finite(v):
    return v is not None and math.isfinite(v)


def saturation(values, limits=None, initial_condition=None):
    """Séjours à une limite physique CONNUE, qualifiés (v1.2.0, docs/science/lot4/amendement-diagnostic-saturation-v1.2.md).
    `limits` = (basse, haute) ou None : sans limites, rien n'est évalué (`assessable` = False). `initial_condition` = "normal" si l'appelant déclare que la ligne de base
    du début de fenêtre est une condition initiale normale. Chaque séjour reçoit un état : confirmed (atteint depuis l'intérieur de la plage), normal_initial (début de
    fenêtre ET déclaré ET ne couvre pas toute la fenêtre), indeterminate (tout le reste). Aucune donnée n'est supprimée."""
    if limits is None:
        return dict(assessable=False, bounds=[], runs=[], fraction=0.0, fractionByStatus=dict(confirmed=0.0, normalInitial=0.0, indeterminate=0.0))
    low, high = limits
    result, runs_out = [], []
    n = len(values)
    for side, level, test in (("max", high, lambda v: v is not None and v >= high), ("min", low, lambda v: v is not None and v <= low)):
        runs = [(a, b) for a, b in _runs([test(v) for v in values]) if b - a + 1 >= MIN_RUN]
        if runs:
            result.append(dict(side=side, level=level, intervals=runs, samples=sum(b - a + 1 for a, b in runs)))
        for a, b in runs:
            if a == 0:
                status = "normal_initial" if (initial_condition == "normal" and b < n - 1) else "indeterminate"
            else:
                prev = values[a - 1]
                status = "confirmed" if _finite(prev) and low < prev < high else "indeterminate"
            runs_out.append(dict(start=a, end=b, side=side, status=status))
    runs_out.sort(key=lambda r: r["start"])
    samples = sum(r["samples"] for r in result)
    share = lambda st: sum(r["end"] - r["start"] + 1 for r in runs_out if r["status"] == st) / max(1, n)
    return dict(assessable=True, limits=[low, high], bounds=result, runs=runs_out, fraction=samples / max(1, n),
                fractionByStatus=dict(confirmed=share("confirmed"), normalInitial=share("normal_initial"), indeterminate=share("indeterminate")))


def possible_sensor_dropout(values):
    """Indices d'échantillons suspects de perte de capteur (valeur exactement à un extremum observé, atteinte par un saut aberrant)."""
    finite = [v for v in values if v is not None and math.isfinite(v)]
    if len(finite) < 8:
        return []
    jumps = [abs(b - a) for a, b in zip(values, values[1:]) if a is not None and b is not None and math.isfinite(a) and math.isfinite(b)]
    mid = median(jumps)
    mad = median(abs(j - mid) for j in jumps)
    scale = mad if mad > 0 else (sum(jumps) / len(jumps) if sum(jumps) > 0 else 0.0)
    if scale == 0:
        return []
    flagged = set()
    for level in (min(finite), max(finite)):
        for a, b in _runs([v == level for v in values]):
            # saut d'entrée ou de sortie du plateau, mesuré avec le voisin hors plateau
            edges = []
            if a > 0 and values[a - 1] is not None: edges.append(abs(values[a] - values[a - 1]))
            if b + 1 < len(values) and values[b + 1] is not None: edges.append(abs(values[b + 1] - values[b]))
            if edges and max(0.6745 * (e - mid) / scale if mad > 0 else (e - mid) / scale for e in edges) > ROBUST_Z and (b - a + 1) < len(values) // 2:
                flagged.update(range(a, b + 1))
    return sorted(flagged)


def cadence(timestamps_s):
    steps = [b - a for a, b in zip(timestamps_s, timestamps_s[1:])]
    positive = [s for s in steps if s > 0]
    duplicates = sum(1 for s in steps if s == 0)
    return dict(samples=len(timestamps_s), duplicate_timestamps=duplicates, duplicate_fraction=duplicates / max(1, len(steps)),
                median_step_s=median(positive) if positive else None, min_step_s=min(positive) if positive else None, max_step_s=max(positive) if positive else None,
                reversed=sum(1 for s in steps if s < 0),
                clock_resolution_coarser_than_sampling=duplicates > 0)


def diagnose(timestamps_s, values, role, limits=None, initial_condition=None):
    """role : 'MV' (commande : la saturation compte) ou 'PV' (mesure : la saturation et la perte de capteur comptent). limits : (basse, haute) connues ou None."""
    if role not in ("MV", "PV") or len(timestamps_s) != len(values):
        raise ValueError("signal_diagnosis_input")
    out = dict(algorithmVersion="1.2.0", saturation=saturation(values, limits, initial_condition), cadence=cadence(timestamps_s))
    if role == "PV":
        out["possibleSensorDropout"] = possible_sensor_dropout(values)
    return out


def diagnose_payload(payload):
    """Opération IPC `diagnose_signal` : lit un CSV (mêmes limites et formats que `inspect_csv`/`analyze_csv`) et diagnostique UNE colonne de valeurs.
    Entrée : raw, delimiter, timeColumn, valueColumn, role ('MV'|'PV') ; facultatif format. Lecture seule : aucune donnée n'est modifiée ni écartée."""
    keys = {"raw", "delimiter", "timeColumn", "valueColumn", "role"}
    if not isinstance(payload, dict) or not keys <= payload.keys() <= keys | {"format", "unit", "limits", "rowStart", "rowEnd", "initialCondition"}:
        raise ValueError("diag_mapping")
    window = None
    if "rowStart" in payload or "rowEnd" in payload:
        first, last = payload.get("rowStart"), payload.get("rowEnd")
        if type(first) is not int or type(last) is not int or not 0 <= first < last:
            raise ValueError("diag_mapping")
        window = (first, last)
    limits = payload.get("limits")
    initial_condition = payload.get("initialCondition")
    if initial_condition not in (None, "normal"):
        raise ValueError("signal_diagnosis_input")
    if limits is not None:
        if (not isinstance(limits, dict) or limits.keys() != {"low", "high"} or any(type(limits[k]) not in (int, float) or not math.isfinite(limits[k]) for k in limits)
                or not limits["low"] < limits["high"]):
            raise ValueError("diag_mapping")
        limits = (float(limits["low"]), float(limits["high"]))
    else:
        limits = conventional_limits(payload.get("unit"))
    from csv_format import from_payload
    from csv_quality import read_table
    headers, rows = read_table(payload)
    row_offset = 0
    if window is not None:
        if window[1] >= len(rows):
            raise ValueError("diag_mapping")
        rows, row_offset = rows[window[0]:window[1] + 1], window[0]       # inclusive data-row indices, like the step identification; the source stays intact
    time_column, value_column, role = payload["timeColumn"], payload["valueColumn"], payload["role"]
    if (not isinstance(time_column, str) or time_column not in headers or not isinstance(value_column, str) or value_column not in headers
            or time_column == value_column or role not in ("MV", "PV")):
        raise ValueError("diag_mapping")
    try:
        fmt = from_payload(payload, payload["delimiter"])
    except ValueError as error:
        raise ValueError("diag_mapping") from error
    ti, vi = headers.index(time_column), headers.index(value_column)
    stamps, values = [], []
    for row in rows:
        try:
            stamps.append(fmt.timestamp(row[ti]).timestamp())
        except (ValueError, OverflowError) as error:
            raise ValueError("diag_data") from error
        cell = row[vi].strip()
        try:
            value = fmt.number(cell) if cell else None
        except ValueError:
            value = None
        values.append(value if value is not None and math.isfinite(value) else None)
    if sum(v is not None for v in values) < 8:
        raise ValueError("diag_data")
    # les valeurs manquantes ou invalides restent des trous : elles ne sont ni comblées ni supprimées ; les règles ne portent que sur les valeurs présentes
    row_of = [i for i, v in enumerate(values) if v is not None]                # index dans les valeurs présentes -> ligne de DONNÉES d'origine (0 = première ligne après l'en-tête)
    out = diagnose([stamps[i] for i in row_of], [values[i] for i in row_of], role, limits, initial_condition)
    for bound in out["saturation"].get("bounds", []):
        bound["intervals"] = [(row_of[a] + row_offset, row_of[b] + row_offset) for a, b in bound["intervals"]]       # rows of the ORIGINAL file, even for a window
    if "possibleSensorDropout" in out:
        out["possibleSensorDropout"] = [row_of[i] + row_offset for i in out["possibleSensorDropout"]]
    out.update(totalRows=len(rows), usedRows=len(row_of), missingOrInvalidRows=len(rows) - len(row_of), rowIndexBase="data row, 0 = first row after the header", firstRow=row_offset)
    return out
