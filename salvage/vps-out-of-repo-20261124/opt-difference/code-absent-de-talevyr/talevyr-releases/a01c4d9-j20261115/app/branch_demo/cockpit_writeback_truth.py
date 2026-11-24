from __future__ import annotations

from copy import deepcopy
from typing import Any

ROLE_PRIORITY_FOR_OFFLOAD = ['rules_arbiter', 'companion_director', 'npc_director', 'narrator']


def _usable_band(value: str) -> bool:
    return str(value or '') in {'ready', 'watch'}


def _slot_sort_key(card: dict[str, Any]) -> tuple[int, int, int, str]:
    readiness = 0 if str(card.get('readinessBand') or '') == 'ready' else 1
    model = 0 if str(card.get('modelTruthBand') or '') == 'ready' else 1
    continuity = int(card.get('continuityRoleCount') or 0)
    label = str(card.get('slotLabel') or card.get('slotId') or '')
    return (continuity, readiness + model, int(card.get('tableFacingRoleCount') or 0), label)


def _rank_alternates(slot_cards: list[dict[str, Any]], current_slot_id: str) -> list[dict[str, Any]]:
    strong: list[dict[str, Any]] = []
    soft: list[dict[str, Any]] = []
    for card in slot_cards:
        if str(card.get('slotId') or '') == str(current_slot_id or ''):
            continue
        readiness = str(card.get('readinessBand') or '')
        reachability = str(card.get('runtimeReachabilityBand') or '') or str(card.get('launchReachabilityBand') or '')
        model = str(card.get('modelTruthBand') or '')
        if _usable_band(readiness) and _usable_band(reachability) and _usable_band(model):
            strong.append(card)
            continue
        if readiness in {'idle', 'ready', 'watch'} and reachability in {'idle', 'ready', 'watch'} and model in {'idle', 'ready', 'watch'}:
            soft.append(card)
    strong.sort(key=_slot_sort_key)
    soft.sort(key=_slot_sort_key)
    return strong + soft


def _make_action(action_id: str, label: str, summary: str, patch: dict[str, str], *, rationale: str) -> dict[str, Any]:
    return {
        'actionId': action_id,
        'kind': 'routing_repair',
        'label': label,
        'summary': summary,
        'rationale': rationale,
        'routingMode': 'manual_per_role',
        'perRoleSlotPatch': deepcopy(patch),
        'rolesTouched': [str(key) for key in patch.keys() if str(key)],
        'roleCount': len([key for key in patch.keys() if str(key)]),
        'stageOnly': True,
        'explicitSaveRequired': True,
        'autoApplyBlocked': True,
        'activateRoleChangeBlocked': True,
        'warmRoleMutationBlocked': True,
        'providerPoolMutationBlocked': True,
        'truthBoundary': 'staged routing repair only; no live auto-apply and no runtime thrash',
    }


def build_cockpit_writeback_truth(snapshot: dict[str, Any] | None) -> dict[str, Any]:
    data = snapshot if isinstance(snapshot, dict) else {}
    role_rows = [row for row in (data.get('roleRows') or []) if isinstance(row, dict)]
    slot_cards = [row for row in (data.get('slotCards') or []) if isinstance(row, dict)]
    warnings = [row for row in (data.get('warnings') or []) if isinstance(row, dict)]
    by_role = {str(row.get('role') or ''): row for row in role_rows}
    by_slot = {str(row.get('slotId') or ''): row for row in slot_cards}
    warning_codes = {str(row.get('code') or '') for row in warnings}
    actions: list[dict[str, Any]] = []
    seen_patches: set[tuple[tuple[str, str], ...]] = set()

    def register(action: dict[str, Any] | None) -> None:
        if not isinstance(action, dict):
            return
        patch = action.get('perRoleSlotPatch') if isinstance(action.get('perRoleSlotPatch'), dict) else {}
        key = tuple(sorted((str(role), str(slot)) for role, slot in patch.items() if str(role) and str(slot)))
        if not key or key in seen_patches:
            return
        seen_patches.add(key)
        actions.append(action)

    # 1) Split table-facing presentation roles if they sit together on a fragile or concentrated slot.
    presenter = by_role.get('gm_presenter')
    narrator = by_role.get('narrator')
    if presenter and narrator and str(presenter.get('slotId') or '') and str(presenter.get('slotId') or '') == str(narrator.get('slotId') or ''):
        current_slot = by_slot.get(str(presenter.get('slotId') or ''), {})
        if current_slot and (
            str(current_slot.get('modelTruthBand') or '') != 'ready'
            or str(current_slot.get('runtimeReachabilityBand') or '') == 'blocked'
            or int(current_slot.get('tableFacingRoleCount') or 0) >= 2
        ):
            alternates = _rank_alternates(slot_cards, str(current_slot.get('slotId') or ''))
            if alternates:
                target = alternates[0]
                register(_make_action(
                    'split_presentation_roles',
                    'Stage presentation split',
                    f"Move Narrator to {target.get('slotLabel') or target.get('slotId') or 'alternate slot'} so the table-facing presentation load is less concentrated.",
                    {'narrator': str(target.get('slotId') or '')},
                    rationale='bounded write-back: split presenter and narrator across already-known slots without touching activation or provider pool',
                ))

    # 2) If concentration exists, offload one non-table-facing continuity role.
    crowded_slots = [card for card in slot_cards if int(card.get('continuityRoleCount') or 0) >= 3]
    crowded_slots.sort(key=lambda row: (-int(row.get('continuityRoleCount') or 0), str(row.get('slotLabel') or row.get('slotId') or '')))
    if crowded_slots:
        crowded = crowded_slots[0]
        current_slot_id = str(crowded.get('slotId') or '')
        alternates = _rank_alternates(slot_cards, current_slot_id)
        if alternates:
            target = alternates[0]
            crowded_roles = [
                by_role.get(role) for role in ROLE_PRIORITY_FOR_OFFLOAD
                if isinstance(by_role.get(role), dict) and str((by_role.get(role) or {}).get('slotId') or '') == current_slot_id
            ]
            crowded_roles = [row for row in crowded_roles if row]
            if crowded_roles:
                chosen = crowded_roles[0]
                register(_make_action(
                    'offload_concentrated_continuity_role',
                    'Stage continuity offload',
                    f"Move {chosen.get('label') or chosen.get('role') or 'a continuity role'} to {target.get('slotLabel') or target.get('slotId') or 'alternate slot'} to reduce concentration on {crowded.get('slotLabel') or crowded.get('slotId') or 'current slot'}.",
                    {str(chosen.get('role') or ''): str(target.get('slotId') or '')},
                    rationale='bounded write-back: move one continuity-supporting role off the most crowded slot, without changing live activation',
                ))

    # 3) If a continuity-critical role is blocked and a viable alternate exists, stage a direct rescue mapping.
    for role_row in role_rows:
        if not bool(role_row.get('continuityCritical')):
            continue
        slot_id = str(role_row.get('slotId') or '')
        slot_card = by_slot.get(slot_id, {})
        if not slot_card:
            continue
        blocked = str(slot_card.get('runtimeReachabilityBand') or '') == 'blocked' or str(slot_card.get('modelTruthBand') or '') == 'blocked'
        if not blocked:
            continue
        alternates = _rank_alternates(slot_cards, slot_id)
        if not alternates:
            continue
        target = alternates[0]
        register(_make_action(
            f"reroute_{role_row.get('role') or 'continuity_role'}",
            f"Stage reroute for {role_row.get('label') or role_row.get('role') or 'continuity role'}",
            f"Move {role_row.get('label') or role_row.get('role') or 'this role'} to {target.get('slotLabel') or target.get('slotId') or 'alternate slot'} because the current live path is blocked.",
            {str(role_row.get('role') or ''): str(target.get('slotId') or '')},
            rationale='bounded write-back: repair one blocked continuity role through existing slot truth, without implicit apply',
        ))
        break

    if len(actions) > 3:
        actions = actions[:3]

    return {
        'version': 'cockpit_writeback_truth_v1',
        'writebackDiscipline': {
            'mode': 'staged_only',
            'explicitSaveRequired': True,
            'autoApplyBlocked': True,
            'activateRoleChangeBlocked': True,
            'warmRoleMutationBlocked': True,
            'providerPoolMutationBlocked': True,
            'maxRolesTouchedPerAction': 1,
            'truthBoundary': 'bounded staged routing repair only; no live auto-apply and no accidental runtime thrash',
        },
        'repairActions': actions,
        'actionCount': len(actions),
        'hasBoundedRepairPath': bool(actions),
        'warningCodesSeen': sorted(warning_codes),
    }
