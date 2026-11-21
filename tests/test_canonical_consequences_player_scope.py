"""Player canonical-consequence reads stay actor-scoped; no view:canonical grant."""
from __future__ import annotations

import inspect


def test_engine_handler_requires_actor_for_player_scope_not_canonical():
    from branch_demo import router as play_router
    source = inspect.getsource(play_router.api_play_session_canonical_consequences)
    assert "required_scope='view:player'" in source
    assert "required_scope='view:canonical'" in source
    assert 'if actorId:' in source
    # Global/canonical path only when actorId is absent.
    assert source.index('if actorId:') < source.index("required_scope='view:canonical'")


def test_portal_proxy_injects_bound_actor_for_player_canonical_reads():
    from beta import app as portal
    source = inspect.getsource(portal.proxy)
    assert "suffix=='/canonical-consequences'" in source or "suffix == '/canonical-consequences'" in source
    assert 'not gm_cockpit' in source
    assert "query.update(actorId=m['actor'])" in source
    # Players never receive a portal-side upgrade to view:canonical.
    assert "required_scope='view:canonical'" not in source
    assert 'view:canonical' not in source.replace('never grant view:canonical', '')


def test_player_get_allowlist_includes_canonical_consequences_without_gm_paths():
    from beta import app as portal
    assert '/canonical-consequences' in portal.PLAYER_GET
    assert '/gm-assist' not in portal.PLAYER_GET
    assert '/gm-regie' not in portal.PLAYER_GET
