"""
Engine 3: Interface & Access (Web Technologies)
AgroAdvise v4 - Role-Aware Views, Request Handling & Server-Side Validation

Ensures:
1. Role-based screen/action access (FARMER, AGRONOMIST, ADMIN).
2. Server-side re-validation of every incoming request (never trusting client UI alone).
3. Clean delegation to Engine 2 rule logic and Engine 1 persistence layer.
"""

from typing import Dict, Any
from advisory_engine import evaluate_field_advisory, CROP_RULES


ALLOWED_ROLES = {"FARMER", "AGRONOMIST", "ADMIN"}


class AccessDeniedError(PermissionError):
    pass


class RequestValidationError(ValueError):
    pass


def get_role_screen_config(role: str) -> Dict[str, Any]:
    normalized = (role or "").strip().upper()
    if normalized not in ALLOWED_ROLES:
        raise AccessDeniedError(f"Unsupported role: {role}")

    if normalized == "FARMER":
        return {
            "role": "FARMER",
            "visible_screens": ["my_fields", "add_field", "advisory_history"],
            "can_view_all_farmers": False,
        }
    if normalized == "AGRONOMIST":
        return {
            "role": "AGRONOMIST",
            "visible_screens": ["district_fields", "advisory_review", "crop_rules_guide"],
            "can_view_all_farmers": True,
        }
    return {
        "role": "ADMIN",
        "visible_screens": ["all_farmers", "all_fields", "system_health", "audit_logs"],
        "can_view_all_farmers": True,
    }


def validate_server_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    required_fields = ["actor_id", "actor_role", "field", "crop_name"]
    for key in required_fields:
        if key not in payload:
            raise RequestValidationError(f"Missing required field '{key}' in request")

    role = str(payload["actor_role"]).strip().upper()
    if role not in ALLOWED_ROLES:
        raise AccessDeniedError(f"Invalid actor role '{role}'")

    crop_name = str(payload["crop_name"]).strip()
    if crop_name not in CROP_RULES:
        raise RequestValidationError(f"Invalid crop_name '{crop_name}'")

    field = payload["field"]
    if not isinstance(field, dict):
        raise RequestValidationError("'field' must be an object")

    for req_key in ["field_id", "farmer_id", "soil_ph", "soil_moisture_pct", "nitrogen_kg_ha"]:
        if req_key not in field:
            raise RequestValidationError(f"Missing field property '{req_key}'")

    ph = float(field["soil_ph"])
    moisture = float(field["soil_moisture_pct"])
    nitrogen = float(field["nitrogen_kg_ha"])
    rainfall = float(payload.get("rainfall_mm", 0.0))

    if not (3.0 <= ph <= 10.0):
        raise RequestValidationError("Server check failed: soil_ph must be between 3.0 and 10.0")
    if not (0.0 <= moisture <= 100.0):
        raise RequestValidationError("Server check failed: soil_moisture_pct must be between 0 and 100")
    if nitrogen < 0.0:
        raise RequestValidationError("Server check failed: nitrogen_kg_ha cannot be negative")
    if rainfall < 0.0:
        raise RequestValidationError("Server check failed: rainfall_mm cannot be negative")

    if role == "FARMER" and int(payload["actor_id"]) != int(field["farmer_id"]):
        raise AccessDeniedError("Server check failed: FARMER cannot access another farmer's field")

    return {
        "actor_id": int(payload["actor_id"]),
        "actor_role": role,
        "field": field,
        "crop_name": crop_name,
        "rainfall_mm": rainfall,
    }


def handle_advisory_request(payload: Dict[str, Any]) -> Dict[str, Any]:
    clean = validate_server_payload(payload)
    advisory = evaluate_field_advisory(
        field=clean["field"],
        crop_name=clean["crop_name"],
        rainfall_mm=clean["rainfall_mm"],
    )
    return {
        "status": "ok",
        "requested_by": {"actor_id": clean["actor_id"], "role": clean["actor_role"]},
        "advisory": advisory,
    }
