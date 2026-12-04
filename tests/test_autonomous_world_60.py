"""Deterministic autonomous world and local initiative regressions."""
from copy import deepcopy
from branch_demo.world_continuity import _advance_npcs, _advance_fronts
from branch_demo.table_round import _initiative_candidates


def _fixture():
    state={'config':{'language':'fr'},'actors':{'npcs':[
        {'id':'n1','name':'Mira','npcFrame':{'initiativeHooks':[
            {'kind':'warning','label':'Consulter ses contacts'},
            {'kind':'offer','label':'Préparer une proposition'},
        ]}},
        {'id':'dead','name':'Absent'},
    ]}}
    runtime={'clock':{'elapsedMinutes':0},'stats':{},'locations':{},'influences':{},
             'npcs':{'n1':{'actorName':'Mira','lifeStatus':'alive','nextActionAtMinute':480,
                           'currentLocationId':'loc-a','offscreenActionCount':0},
                     'dead':{'lifeStatus':'dead','nextActionAtMinute':480}},
             'fronts':{'f1':{'frontId':'f1','name':'Régie','drive':'Préparer une décision',
                             'status':'active','progress':0,'nextAdvanceAtMinute':480,
                             'cadenceMinutes':480}}}
    return state,runtime


def _advance(state,runtime,end):
    previous=runtime['clock']['elapsedMinutes']
    runtime['clock']['elapsedMinutes']=end
    return (_advance_npcs(state,runtime,current_minute=end),
            _advance_fronts(state,runtime,previous_minute=previous,current_minute=end))


def test_long_ellipse_preserves_npc_cadence_and_stops_escalated_front():
    a,one=_fixture()
    b,split=deepcopy(a),deepcopy(one)
    npc_events,front_events=_advance(a,one,3840)
    assert [r['atMinute'] for r in npc_events]==list(range(480,3841,480))
    assert {r['actorId'] for r in npc_events}=={'n1'}
    assert [r['atMinute'] for r in front_events]==list(range(480,2881,480))
    for end in range(480,3841,480):
        _advance(b,split,end)
    assert one['npcs']==split['npcs']
    assert one['fronts']==split['fronts']
    assert one['influences']==split['influences']
    assert one['stats']==split['stats']
    assert one['fronts']['f1']['status']=='escalated'
    assert _advance(a,one,3840)==([],[])


def test_initiative_selection_excludes_unavailable_actors_and_prefers_recipient():
    def actor(id,loc='a',kind='npc',**extra):
        return {'id':id,'type':kind,'currentLocationId':loc,**extra}
    state={'scene':{'locationId':'a'},'actors':{
        'humans':[actor('human',kind='human')],
        'aiPlayers':[actor('companion',kind='ai')],
        'npcs':[actor('target'),actor('remote','b'),actor('dead',conditions=['dead']),actor('unlisted')],
    },'tablePacing':{'aiCursor':0},'history':[
        {'type':'player','visibility':'shared','details':{'actorId':'human','addressedToActorId':'target'}}
    ]}
    turn={'turnOrder':['human','companion','target','remote','dead']}
    assert [a['id'] for a in _initiative_candidates(state,turn)]==['target','companion']
    state['history']=[]
    assert [a['id'] for a in _initiative_candidates(state,turn)]==['companion','target']
    state['tablePacing']['aiCursor']=1
    assert [a['id'] for a in _initiative_candidates(state,turn)]==['target','companion']
