"""MKR local process entry point."""
import hashlib
import json
import re
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from csv_quality import process_csv

ENGINE_VERSION = "0.10.0"
# Contract of the WPF-Python bridge. The protocol version stays 1 (message envelope); the revision counts additions to the operation set and
# the payload fields (LOT 1). Every operation served by respond() MUST be listed here and documented in docs/communication/ (a test enforces both).
CONTRACT_REVISION = 12
OPERATIONS = (
    "analyze_csv", "assess_model", "assess_trial", "calculate_integrator_pi", "calculate_pi", "calculate_simc_pid", "check_model_drift", "classify_response", "compare_families", "compare_models",
    "compare_tunings", "convert_block_settings", "describe_contract", "diagnose_signal", "find_steps", "identify_arx", "identify_broida", "identify_closed_loop",
    "identify_fopdt", "identify_integrator", "identify_ipdt", "identify_sopdt", "inspect_csv", "lookup_blocks", "orient_trial", "ping", "preview_trial", "recommend_blocks",
    "recommend_tuning", "select_strategy", "simulate_open_loop", "simulate_pi", "simulate_pi_combined", "simulate_pi_robustness",
    "simulate_pi_transition", "simulate_pid_experimental", "suggest_criteria", "suggest_tolerances",
)
MAX_REQUEST_BYTES = 2_900_000


def library_versions():
    """Versions des bibliothèques qui font les calculs (traçabilité, cahier directeur LOT 1) : lues dans les métadonnées d'installation, sans importer
    numpy ni scipy (le démarrage du moteur ne doit pas payer leur import). Une bibliothèque absente vaut None, jamais une version devinée."""
    import platform
    from importlib import metadata

    def installed(name):
        try:
            return metadata.version(name)
        except metadata.PackageNotFoundError:
            return None
    return {"python": platform.python_version(), "numpy": installed("numpy"), "scipy": installed("scipy")}


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def model_digest(payload):
    """Condensat du modèle réglé (famille, gain, tau, retard, second tau ; flottants en IEEE-754 big-endian hexadécimal, absent = '-').
    Lie la preuve de validation au modèle effectivement réglé : un drapeau « accepté » copié d'une autre étude ou périmé est refusé.
    Ce n'est PAS une authentification : le moteur est un processus enfant local (tubes stdin/stdout), tout client qui peut le lancer
    peut aussi calculer ce condensat (voir docs/validation/matrice-qualification-candidate.md, restriction IPC)."""
    def enc(value):
        if value is None:
            return "-"
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return "?"
        return struct.pack(">d", float(value)).hex()
    parts = [str(payload.get("family"))] + [enc(payload.get(k)) for k in ("gain", "tauSeconds", "delaySeconds", "secondTauSeconds")]
    return hashlib.sha256(";".join(parts).encode()).hexdigest()


def respond(raw):
    response = {"version": 1, "requestId": None, "engineVersion": ENGINE_VERSION}
    try:
        if len(raw) > MAX_REQUEST_BYTES:
            raise ValueError("Request exceeds input limit")
        request = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)
    except (ValueError, RecursionError):
        return {**response, "error": {"code": "invalid_json"}}

    request_id = request.get("requestId") if isinstance(request, dict) else None
    if isinstance(request_id, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,64}", request_id):
        response["requestId"] = request_id

    if (
        response["requestId"] is None
        or request.keys() != {"version", "requestId", "operation", "payload"}
        or type(request["version"]) is not int
        or not isinstance(request["operation"], str)
        or not isinstance(request["payload"], dict)
    ):
        code = "invalid_request"
    elif request["version"] != 1:
        code = "unsupported_version"
    elif request["operation"] in ("lookup_blocks", "convert_block_settings", "recommend_blocks"):
        from block_catalogue import lookup, convert, recommend
        operation = {"lookup_blocks": lookup, "convert_block_settings": convert,
                     "recommend_blocks": recommend}[request["operation"]]
        try:
            return {**response, "result": operation(request["payload"])}
        except ValueError as error:
            code = str(error)
    elif request["operation"] == "select_strategy":
        from strategy_selection import select
        try:
            return {**response, "result": select(request["payload"])}
        except ValueError as error:
            code = str(error)
    elif request["operation"] == "compare_tunings":
        from tuning_comparison import compare
        try:
            return {**response, "result": compare(request["payload"])}
        except ValueError as error:
            code = str(error)
    elif request["operation"] == "identify_arx":
        try:
            from arx import identify as identify_arx
            return {**response, "result": identify_arx(request["payload"])}
        except ValueError as error:
            code = str(error) if str(error).startswith("arx_") else "fit_data"
    elif request["operation"] == "recommend_tuning":
        from recommend import calculate as recommend
        payload = request["payload"]
        # A tuning is never computed for a model whose independent validation is not declared accepted (LOT 0b, P0-4). The engine has no state:
        # the proof travels in the request (modelValidation.accepted is exactly True, no declared drift) and is refused otherwise.
        validation = payload.get("modelValidation", "missing") if isinstance(payload, dict) else "missing"
        if not (isinstance(validation, dict) and validation.get("accepted") is True and validation.get("drift") in (None, False)
                and validation.get("modelDigest") == model_digest(payload)):
            code = "recommend_model_not_validated"
        else:
            try:
                return {**response, "result": recommend({k: v for k, v in payload.items() if k != "modelValidation"})}
            except ValueError as error:
                code = str(error) if str(error).startswith("recommend_") else "recommend_input"
    elif request["operation"] == "check_model_drift":
        from model_drift import check
        try:
            return {**response, "result": check(request["payload"])}
        except ValueError as error:
            code = str(error)
    elif request["operation"] == "identify_closed_loop":
        from closed_loop import identify
        try:
            return {**response, "result": identify(request["payload"])}
        except ValueError as error:
            code = str(error)
    elif request["operation"] == "calculate_integrator_pi":
        from pi_tuning_integrator import calculate
        try:
            return {**response, "result": calculate(request["payload"])}
        except ValueError as error:
            code = str(error)
    elif request["operation"] in ("calculate_pi", "calculate_simc_pid", "simulate_pi", "simulate_open_loop", "simulate_pi_transition"):
        if request["operation"] == "calculate_pi":
            from pi_tuning import calculate
        elif request["operation"] == "calculate_simc_pid":
            from pid_tuning import calculate
        elif request["operation"] == "simulate_pi":
            from pi_simulation import calculate
        elif request["operation"] == "simulate_pi_transition":
            from pi_mode_transition import calculate
        else:
            from open_loop_simulation import calculate
        try:
            result = calculate(request["payload"])
        except ValueError as error:
            code = str(error)
        else:
            return {**response, "result": result}
    elif request["operation"] in ("identify_fopdt", "identify_sopdt", "identify_integrator", "identify_ipdt", "identify_broida",
                                  "compare_models", "assess_model", "suggest_criteria", "find_steps", "suggest_tolerances", "classify_response", "orient_trial", "compare_families"):
        try:
            if request["operation"] == "compare_models":
                from model_comparison import compare as identify
            elif request["operation"] == "assess_model":
                from validation_gate import assess as identify
            elif request["operation"] == "suggest_criteria":
                from validation_gate import suggest as identify
            elif request["operation"] == "find_steps":
                from step_finder import find as identify
            elif request["operation"] == "suggest_tolerances":
                from fopdt import suggest_tolerances as identify
            elif request["operation"] == "classify_response":
                from response_class import classify as identify
            elif request["operation"] == "orient_trial":
                from trial_orientation import orient as identify
            elif request["operation"] == "compare_families":
                from family_comparison import compare as identify
            elif request["operation"] == "identify_fopdt":
                from fopdt import identify
            elif request["operation"] == "identify_sopdt":
                from sopdt import identify
            elif request["operation"] == "identify_ipdt":
                from ipdt import identify
            elif request["operation"] == "identify_broida":
                from broida import identify
            else:
                from integrator import identify
            result = identify(request["payload"])
        except ImportError:
            code = "fit_dependency"
        except ValueError as error:
            error_code = str(error)
            code = error_code if error_code.startswith(("fit_", "csv_", "broida_")) else "fit_data"
        else:
            return {**response, "result": result}
    elif request["operation"] == "diagnose_signal":
        try:
            from signal_diagnosis import diagnose_payload
            result = diagnose_payload(request["payload"])
        except ValueError as error:
            code = str(error) if str(error).startswith(("diag_", "csv_")) else "diag_data"
        else:
            return {**response, "result": result}
    elif request["operation"] == "assess_trial":
        try:
            from trial_assistant import assess
            result = assess(request["payload"])
        except ValueError as error:
            code = str(error) if str(error).startswith("assess_") else "assess_data"
        else:
            return {**response, "result": result}
    elif request["operation"] == "simulate_pid_experimental":
        try:
            from pid_simulation import calculate as simulate_pid
            result = simulate_pid(request["payload"])
        except ValueError as error:
            value = str(error)
            code = value if value.startswith(("pid_", "sim_")) else "pid_input"
        else:
            return {**response, "result": result}
    elif request["operation"] == "simulate_pi_combined":
        try:
            from pi_combined_robustness import calculate_combined
            result = calculate_combined(request["payload"])
        except ValueError as error:
            code = str(error) if str(error).startswith(("sim_", "combined_")) else "combined_input"
        else:
            return {**response, "result": result}
    elif request["operation"] == "simulate_pi_robustness":
        try:
            from pi_robustness import calculate_sensitivity
            result = calculate_sensitivity(request["payload"])
        except ValueError as error:
            message = str(error)
            code = message if message.startswith(("sim_", "robust_")) else "robust_input"
        else:
            return {**response, "result": result}
    elif request["operation"] == "preview_trial":
        try:
            from trial_preview import preview
            result = preview(request["payload"])
        except ValueError as error:
            code = str(error) if str(error).startswith(("preview_", "csv_")) else "preview_data"
        else:
            return {**response, "result": result}
    elif request["operation"] in ("inspect_csv", "analyze_csv"):
        try:
            result = process_csv(request["payload"], request["operation"] == "inspect_csv")
        except ValueError as error:
            code = str(error) if str(error).startswith(("csv_", "invalid_request")) else "invalid_request"
        else:
            return {**response, "result": result}
    elif request["operation"] not in ("ping", "describe_contract"):
        code = "unsupported_operation"
    elif request["payload"]:
        code = "invalid_request"
    elif request["operation"] == "describe_contract":
        return {**response, "result": {"protocolVersion": 1, "contractRevision": CONTRACT_REVISION, "operations": list(OPERATIONS),
                                       "libraries": library_versions()}}
    else:
        return {**response, "result": {"status": "ready"}}

    return {**response, "error": {"code": code}}


def _request_id(raw):
    """The request id of a raw request if it can be read safely, so that even a failure reply answers the right request."""
    try:
        request = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)
        value = request.get("requestId") if isinstance(request, dict) else None
        return value if isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,64}", value) else None
    except (ValueError, RecursionError, UnicodeDecodeError):
        return None


def serve(raw):
    """One request in, one JSON document out, whatever happens inside: an unexpected exception or a non-finite number in a result
    becomes a coded error instead of a traceback and an empty reply (the caller never has to guess why the engine stopped)."""
    try:
        response = respond(raw)
    except Exception:                      # noqa: BLE001 - last line of defence at the process boundary; the code carries no detail
        response = {"version": 1, "requestId": _request_id(raw), "engineVersion": ENGINE_VERSION, "error": {"code": "engine_failure"}}
    try:
        return json.dumps(response, separators=(",", ":"), allow_nan=False).encode("utf-8")
    except (ValueError, TypeError):
        failed = {"version": 1, "requestId": response.get("requestId"), "engineVersion": ENGINE_VERSION, "error": {"code": "engine_non_finite"}}
        return json.dumps(failed, separators=(",", ":")).encode("utf-8")


if __name__ == "__main__":
    sys.stdout.buffer.write(serve(sys.stdin.buffer.read(MAX_REQUEST_BYTES + 1)))
