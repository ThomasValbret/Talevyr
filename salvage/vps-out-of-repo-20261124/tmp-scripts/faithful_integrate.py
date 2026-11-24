from pathlib import Path
root=Path('/opt/talevyr-worktrees/faithful-intentions')
p=root/'branch_demo/engine.py';s=p.read_text()
# One accepted interpretation is used by every internal expression consumer.
for name in ('_classify_player_expression','_coerce_expression_targets','_build_player_intent','_arbitrate_player_intent'):
 start=s.index('def '+name+'(');end=s.index('\n',start)
 line=s[start:end];line=line.replace("explicit_expression_class: str = '')", "explicit_expression_class: str = '', interpretation: dict[str, Any] | None = None)")
 s=s[:start]+line+s[end:]
start=s.index('def _classify_player_expression(');at=s.index("    explicit_expression_class =",start)
s=s[:at]+"    if interpretation is not None:\n        return str(interpretation['retainedClass'])\n"+s[at:]
# Only these functions own downstream expression classification.
for name,nextname in [('_coerce_expression_targets','_freeform_intent_needs_roll'),('_build_player_intent','_arbitrate_player_intent'),('_arbitrate_player_intent',None)]:
 start=s.index('def '+name+'(');end=s.find('\ndef ',start+5) if nextname is None else s.index('def '+nextname+'(',start+5)
 segment=s[start:end].replace('explicit_expression_class=explicit_expression_class)', 'explicit_expression_class=explicit_expression_class, interpretation=interpretation)')
 s=s[:start]+segment+s[end:]
# Preserve the source decision in arbitration diagnostic/canonical receipt.
start=s.index('def _arbitrate_player_intent(');at=s.index("    expression_class =",start)
s=s[:at]+"    if interpretation is not None:\n        player_intent['interpretation'] = deepcopy(interpretation)\n        player_intent['expressionClassSource'] = interpretation['origin']\n"+s[at:]
start=s.index('def submit_action(');at=s.index("    actor = _get_actor_by_id(state, actor_id)",start)
s=s[:at]+"    interpretation = None\n    if payload.get('expressionMode'):\n        from branch_demo.table_intents import interpret_contribution\n        interpretation = interpret_contribution(original_text, str(payload['expressionMode']))\n        if interpretation['status'] == 'clarify':\n            raise ValueError(interpretation['question'])\n        if explicit_expression_class not in {'', 'auto', interpretation['retainedClass']}:\n            raise ValueError('L’interprétation préparée ne correspond plus à ce texte. Précisez votre intention.')\n        explicit_expression_class = interpretation['retainedClass']\n"+s[at:]
start=s.index('def submit_action(');at=s.index('player_intent, arbitration_decision = _arbitrate_player_intent(',start);end=s.index('\n',at)
line=s[at:end].replace('explicit_expression_class=explicit_expression_class)','explicit_expression_class=explicit_expression_class, interpretation=interpretation)');s=s[:at]+line+s[end:]
# Source position is never replaced by a scene default during normalization.
at=s.index("        'name': str(source.get('name') or fallback_name)",s.index('def _normalize_actor('))
s=s[:at]+"        **({'currentLocation': source['currentLocation']} if isinstance(source.get('currentLocation'), str) and source['currentLocation'].strip() else {}),\n"+s[at:]
# Fresh server minted opening contract, legacy checkpoints stay legacy.
at=s.index("            'campaignName': campaign_name,",s.index('def create_')) if 'def create_' in s else -1
assert at>=0
s=s[:at]+"            'openingPresenceProtocol': 'initial_positions_v1',\n"+s[at:]
s=s.replace("        campaign_frame.validate_opening(state, provider_opening)\n", "        campaign_frame.validate_opening(state, provider_opening)\n        from branch_demo.opening_presence import validate_initial_positions\n        initial_positions = validate_initial_positions(state, provider_opening)\n",1)
s=s.replace("    from branch_demo.narrative_focus import reconcile_preplay_opening_location\n", "    from branch_demo.opening_presence import apply_initial_positions\n    apply_initial_positions(state, initial_positions)\n    from branch_demo.narrative_focus import reconcile_preplay_opening_location\n",1)
at=s.index("    from branch_demo.launch_round import opening_instruction",s.index('def _opening_frame_provider_prompt_bundle('))
s=s[:at]+"    if (state.get('meta') or {}).get('openingPresenceProtocol') == 'initial_positions_v1':\n        user['requiredJsonShape']['initialPositions'] = [{'actorId': 'accepted actor ID', 'locationRef': {'id': 'accepted location ID', 'label': 'accepted location name'}}]\n        user['presenceContract'] = {'actors': [{'id': a.get('id'), 'name': a.get('name'), 'currentLocation': a.get('currentLocation')} for bucket in ('humans', 'aiPlayers', 'npcs') for a in actors.get(bucket, [])], 'rule': 'Establish a coherent opening position for every human and AI player in initialPositions, using only accepted campaignFrame location IDs. Preserve an already established position. Characters may start separately; do not infer co-location from the scene. Describe these same positions in the opening. NPC positions may be supplied when not yet established.'}\n"+s[at:]
p.write_text(s)
p=root/'branch_demo/canonical_consequences.py';s=p.read_text();start=s.index('def _proposal_authority_guard(');at=s.index("        if not success and not partial:",start)
s=s[:at]+"        from branch_demo.opening_presence import local_effect_allowed\n        present, presence_reason = local_effect_allowed(state, acting_actor_id, data.get('locationId'))\n        if not present:\n            return False, presence_reason\n"+s[at:];p.write_text(s)
p=root/'branch_demo/state_changes.py';s=p.read_text().replace("origin = roster[actor_id].get('currentLocation') or trial.get('scene', {}).get('location', '')\n    for actor in roster.values():\n        if not actor.get('currentLocation'): actor['currentLocation'] = origin", "origin = roster[actor_id].get('currentLocation')")
s=s.replace("and actor['currentLocation'] == origin and len(acting_moves) == 1", "and origin and actor.get('currentLocation') == origin and len(acting_moves) == 1")
s=s.replace("if target.get('currentLocation') != actor.get('currentLocation'):","if not actor.get('currentLocation') or target.get('currentLocation') != actor.get('currentLocation'):")
s=s.replace("if not target or target_id == aid or target['currentLocation'] != actor['currentLocation']:","if not target or target_id == aid or not actor.get('currentLocation') or target.get('currentLocation') != actor.get('currentLocation'):")
p.write_text(s)
p=root/'branch_demo/table_intents.py';s=p.read_text().replace("def intent_kind(text):\n    value", "def intent_kind(text):\n    if social_aim(text):\n        return 'parley'\n    value")
s=s.replace("))and not future", "))and not re.search(r'\\b(?:demain|plus tard)\\b',value)")
p.write_text(s)
p=root/'beta/contributions.py';s=p.read_text().replace("OPEN=('received','waiting','dispatching','uncertain')", "OPEN=('received','waiting','dispatching','uncertain','needs_confirmation')")
s=s.replace('AND status IN ({slots})','AND superseded_by=\'\' AND status IN ({slots})')
p.write_text(s)
