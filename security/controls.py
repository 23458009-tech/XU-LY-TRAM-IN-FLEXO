"""Strict privacy controls; platform privacy must also be enabled in Streamlit settings."""
import os

SENSITIVE_PREFIXES = (
    "fdm_result", "fdm_src", "fdm_cfg", "fdm_ai_", "fdm_filename",
    "fdm_tiff_export", "fdm_approve_export", "fdm_zip_export",
    "fdm_upload_signature", "fdm_security_"
)

def get_security_config(secrets_obj=None):
    def read(name, default):
        value = os.getenv(name)
        if value:
            return value
        try:
            return str(secrets_obj.get(name, default)) if secrets_obj is not None else default
        except Exception:
            return default
    return {
        "security_mode": read("FDM_SECURITY_MODE", "strict").lower(),
        "deployment_access": read("FDM_DEPLOYMENT_ACCESS", "private").lower(),
        "allow_ai_cloud": read("FDM_ALLOW_AI_CLOUD", "true").lower() in {"1","true","yes","on"},
        "max_upload_mb": int(read("FDM_MAX_UPLOAD_MB", "500")),
    }

def clear_fdm_session(session_state):
    removed = 0
    for key in list(session_state.keys()):
        if key.startswith(SENSITIVE_PREFIXES):
            try:
                del session_state[key]
                removed += 1
            except Exception:
                pass
    return removed

def verify_private_deployment(config):
    if config.get("deployment_access") != "private":
        return False, "Hãy đặt ứng dụng thành Private trong Streamlit Cloud → Settings → Sharing."
    if config.get("security_mode") != "strict":
        return False, "FDM_SECURITY_MODE phải là strict."
    return True, "Strict/private configuration present; platform sharing must still be private."
