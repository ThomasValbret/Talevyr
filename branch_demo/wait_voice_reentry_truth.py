from __future__ import annotations

from copy import deepcopy
from typing import Any

VISIBLE_WAIT_STATES = {"perceptible_wait", "sustained_wait", "soft_stall_watch"}
RESET_REENTRY_STATES = {"scene_break_reset", "continuity_boundary_reset", "carryover_wait_voice_blocked"}

WAIT_VOICE_REENTRY_THRESHOLDS_MS = {
    "first_hint_restraint": 2600,
    "resumed_cadence_guard": 9000,
}

_WAIT_VOICE_REENTRY_ROWS = [
    {"value": "none", "label": "No fresh reentry claim"},
    {"value": "fresh_wait_voice_ready", "label": "Fresh wait voice ready"},
    {"value": "first_hint_restrained", "label": "First hint restrained after reset"},
    {"value": "resumed_cadence_blocked", "label": "Resumed cadence blocked"},
]


def wait_voice_reentry_rows() -> list[dict[str, str]]:
    return [dict(row) for row in _WAIT_VOICE_REENTRY_ROWS]


def wait_voice_reentry_label(state: str) -> str:
    return {
        "none": "No fresh reentry claim",
        "fresh_wait_voice_ready": "Fresh wait voice ready",
        "first_hint_restrained": "First hint restrained after reset",
        "resumed_cadence_blocked": "Resumed cadence blocked",
    }.get(str(state or ""), str(state or "unknown"))


def wait_voice_reentry_band(state: str) -> str:
    if state == "fresh_wait_voice_ready":
        return "ready"
    if state in {"first_hint_restrained", "resumed_cadence_blocked"}:
        return "watch"
    return "idle"


def build_wait_voice_reentry_truth_manifest() -> dict[str, Any]:
    return {
        "states": wait_voice_reentry_rows(),
        "thresholdsMs": deepcopy(WAIT_VOICE_REENTRY_THRESHOLDS_MS),
        "sharedAcrossPlayAndTable": True,
        "freshWaitVoiceAfterReset": True,
        "firstHintRestraint": True,
        "noResumedCadence": True,
        "bands": {
            "idle": "no reentry claim needed",
            "watch": "fresh scene reentry is intentionally restrained or cadence-blocked",
            "ready": "a new wait voice may re-enter as a fresh texture after the reset window",
        },
    }


def resolve_wait_voice_reentry_truth(
    *,
    wait_texture_reset_state: str = "none",
    wait_state: str = "none",
    proposed_hint_owner: str = "wait_surface",
    previous_reset_hint_owner: str = "",
    elapsed_since_reset_ms: int | float = 0,
) -> dict[str, Any]:
    wait_texture_reset_state = str(wait_texture_reset_state or "none")
    wait_state = str(wait_state or "none")
    proposed_hint_owner = str(proposed_hint_owner or "wait_surface")
    previous_reset_hint_owner = str(previous_reset_hint_owner or "")
    elapsed_since_reset_ms = max(0, int(elapsed_since_reset_ms or 0))
    cfg = WAIT_VOICE_REENTRY_THRESHOLDS_MS

    if wait_texture_reset_state not in RESET_REENTRY_STATES or wait_state not in VISIBLE_WAIT_STATES:
        state = "none"
        guidance = "No fresh wait-voice reentry discipline is needed here."
        allow_proposed_owner = True
    elif proposed_hint_owner == "wait_surface":
        state = "fresh_wait_voice_ready"
        guidance = "After a reset, the ordinary wait surface may return first as a fresh neutral texture."
        allow_proposed_owner = True
    elif elapsed_since_reset_ms < cfg["first_hint_restraint"]:
        state = "first_hint_restrained"
        guidance = "The first post-reset hint stays restrained so the next scene does not sound like a resumed cadence."
        allow_proposed_owner = False
    elif previous_reset_hint_owner and proposed_hint_owner == previous_reset_hint_owner and elapsed_since_reset_ms < cfg["resumed_cadence_guard"]:
        state = "resumed_cadence_blocked"
        guidance = "A repeated hint owner is withheld briefly so the new scene does not inherit the old waiting cadence."
        allow_proposed_owner = False
    else:
        state = "fresh_wait_voice_ready"
        guidance = "The reset window has breathed enough; a fresh wait voice may re-enter without sounding carried over."
        allow_proposed_owner = True

    return {
        "waitVoiceReentryState": state,
        "waitVoiceReentryLabel": wait_voice_reentry_label(state),
        "waitVoiceReentryBand": wait_voice_reentry_band(state),
        "guidance": guidance,
        "allowProposedOwner": allow_proposed_owner,
        "fallbackHintOwner": "wait_surface" if not allow_proposed_owner else proposed_hint_owner,
        "sharedAcrossPlayAndTable": True,
        "freshWaitVoiceAfterReset": True,
        "firstHintRestraint": True,
        "noResumedCadence": True,
    }
