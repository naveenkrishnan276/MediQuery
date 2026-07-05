import os
import json
import logging
import datetime
from threading import Lock
from typing import Dict, Any, List, Tuple, Optional

logger = logging.getLogger(__name__)
log_lock = Lock()

AUDIT_LOG_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data",
    "audit_log.json"
)

# Persona configuration
PERSONAS = {
    "provider": {"name": "Dr. Olivia", "role": "provider"},
    "patient": {"name": "Patient 9", "role": "patient", "auth_patient_id": "P009"},
    "insurer": {"name": "INS Mutual Agent", "role": "insurer"},
    "admin": {"name": "System Administrator", "role": "admin"}
}

def get_auth_context(headers: Dict[str, str]) -> Tuple[str, str, Optional[str]]:
    """
    Extract role, user name, and authorized patient_id from headers.
    Falls back to 'provider' (Dr. Olivia) to keep backward compatibility.
    
    Supports:
      - X-User-Role: role name
      - X-Patient-Id: patient_id
      - Authorization: Bearer MockToken-<role>[-<patientId>]
    """
    # 1. Parse authorization token if present
    auth_header = headers.get("Authorization", "")
    role = None
    patient_id = None
    
    if auth_header.startswith("Bearer "):
        token = auth_header.replace("Bearer ", "").strip()
        parts = token.split("-")
        if len(parts) >= 2 and parts[0] == "MockToken":
            role = parts[1].lower()
            if len(parts) >= 3:
                patient_id = parts[2]

    # 2. Check individual headers if token not found
    if not role:
        role = headers.get("X-User-Role", "provider").lower()
    
    if not patient_id:
        patient_id = headers.get("X-Patient-Id")

    # Limit to supported roles
    if role not in PERSONAS:
        role = "provider"

    # Assign identity names
    if role == "patient":
        user_name = f"Patient {patient_id or 'P009'}"
        auth_pid = patient_id or "P009"
    else:
        user_name = PERSONAS[role]["name"]
        auth_pid = None

    return user_name, role, auth_pid

def redact_patient_data(patient_dict: Dict[str, Any], role: str) -> Dict[str, Any]:
    """
    Sanitizes patient records by censoring address and contact details for insurer mode.
    """
    if role != "insurer":
        return patient_dict
        
    import copy
    p_copy = copy.deepcopy(patient_dict)
    
    if "name" in p_copy:
        p_copy["name"] = f"Patient {p_copy.get('patient_id', 'Unknown')}"
        
    # Mask contact info
    if "contact" in p_copy:
        p_copy["contact"]["phone"] = "[REDACTED FOR INSURER]"
        p_copy["contact"]["email"] = "[REDACTED FOR INSURER]"
    elif "phone" in p_copy: # flat structures checks if any
        p_copy["phone"] = "[REDACTED FOR INSURER]"
        
    if "email" in p_copy:
        p_copy["email"] = "[REDACTED FOR INSURER]"
        
    # Mask Address
    if "address" in p_copy:
        p_copy["address"] = "[REDACTED FOR INSURER]"
        
    return p_copy

def audit_log_action(
    user: str,
    role: str,
    action: str,
    details: str,
    status: str = "SUCCESS",
    patients_accessed: Optional[List[str]] = None
) -> None:
    """
    Appends an audit trail entry to data/audit_log.json. Thread-safe.
    """
    log_entry = {
         "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
         "user": user,
         "role": role,
         "action": action,
         "details": details,
         "status": status,
         "patients_accessed": patients_accessed or []
    }
    
    with log_lock:
        logs = []
        os.makedirs(os.path.dirname(AUDIT_LOG_PATH), exist_ok=True)
        
        if os.path.exists(AUDIT_LOG_PATH):
            try:
                with open(AUDIT_LOG_PATH, "r", encoding="utf-8") as f:
                    content = f.read().strip()
                    if content:
                        logs = json.loads(content)
            except Exception as e:
                logger.error(f"Failed to read audit log: {e}")
                
        logs.append(log_entry)
        
        try:
            with open(AUDIT_LOG_PATH, "w", encoding="utf-8") as f:
                json.dump(logs, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to write audit log: {e}")
