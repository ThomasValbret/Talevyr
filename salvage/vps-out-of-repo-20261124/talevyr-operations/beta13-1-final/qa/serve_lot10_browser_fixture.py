"""Local graphical acceptance fixture. Only external provider I/O is simulated.
No real credential, internet call or paid inference is used. Never imported by main.
"""
import io
import json
import re
import sys
from urllib.error import HTTPError
import uvicorn
from branch_demo import providers
from main import app

OPENING = ('L’atelier du quai ouvre ses portes après la pluie. Une horlogère a invité votre groupe à examiner une mallette trouvée dans une livraison ordinaire. Sur la table, une photographie montre une trace humide le long de sa poignée.\n\n'
           'La propriétaire vous offre une chaise et explique ce qu’elle sait : le colis vient du dépôt voisin, qui reste ouvert jusqu’à midi. Vos compagnons attendent de savoir comment vous souhaitez commencer.')


def answer(messages):
    prompt=str(messages[-1].get('content',''))
    try: job=json.loads(prompt)
    except (ValueError,TypeError): job={}
    task=job.get('task','')
    if task=='enrich_or_replace_scenario_plan_for_launch_preparation':
        return json.dumps({'title':'La mallette du quai','summary':'Un colis arrivé par erreur conduit le groupe à retrouver son propriétaire et à choisir quoi faire des documents qu’il contient.',
          'publicWorldBrief':'Dans cette ville industrielle, les ateliers réparent des automates et livrent leurs pièces par le canal. Les registres du dépôt sont publics.',
          'openingPressure':'Le dépôt ferme à midi ; il reste du temps pour parler et examiner le colis.',
          'fronts':[{'name':'Le propriétaire','pressure':'Il viendra chercher son colis au prochain passage.'}],
          'beats':[{'label':'La livraison','purpose':'Retrouver la provenance avec le registre ou le témoignage du porteur.'}],
          'npcHooks':['Une horlogère veut rendre le colis à son propriétaire.'], 'memorySeeds':['Le dépôt reste ouvert jusqu’à midi.'],
          'knowledge':[{'id':'depot','title':'Le dépôt du quai','text':'Les registres du dépôt sont consultables le matin par tous les habitants.','visibility':'shared','tags':['quai','livraison']}],
          'characterBriefs':[{'id':a['id'],'biography':f"{a['name']} a travaillé pour les ateliers du canal. Après avoir aidé une famille à réparer une machine, ce personnage a promis de retrouver les pièces manquantes dans leur dernière livraison. L’horlogère connaît cette ancienne collaboration.",'motivation':'Retrouver les pièces prêtées à la famille sans compromettre le travail de l’atelier.'} for a in job.get('charactersToPrepare',[])]},ensure_ascii=False)
    if task=='refine_npc_and_cast_for_launch_preparation':
        return json.dumps({'npcUpdates':[{'id':a['id'],'role':'contact de l’atelier','voice':'directe et calme','hook':'Connaît le registre des livraisons.','agenda':'Terminer la livraison avant midi.'} for a in job.get('currentNpcs',[])],'castNotes':['Les témoins coopèrent lorsque la question est ordinaire.']},ensure_ascii=False)
    if task=='write_opening_frame_for_launch_preparation':
        return json.dumps({'title':'Une livraison inattendue','text':OPENING,'openingPressure':'Le dépôt reste ouvert jusqu’à midi.','firstChoices':['Prendre connaissance du colis et parler à la propriétaire.']},ensure_ascii=False)
    if 'status":"clear|needs_clarification' in prompt or 'canonical_intent' in prompt:
        return json.dumps({'status':'clear','confidence':0.99,'canonical_intent':'','reason':'Intention explicite','question':''})
    if 'one short in-character response' in prompt:
        return 'Le registre est dans le bureau à gauche. Je peux vous le montrer ; cette livraison était attendue ce matin.'
    if 'Return one short third-person action' in prompt or 'three-line structured choice' in prompt:
        name=re.search(r'Actor: (.+)',prompt);name=name.group(1) if name else 'Le compagnon'
        return f'{name} propose de comparer le bordereau au registre du dépôt, puis attend la réponse du groupe.'
    if 'TABLE RESPONSE CONTRACT' in prompt:
        if 'Committed resolution: failure' in prompt or 'Committed resolution: mishap' in prompt:
            return 'L’écriture effacée reste illisible. La tentative ne vous apprend pas le numéro, mais la marque du dépôt sur le papier vous indique où demander le registre. Personne ne vous empêche de poursuivre cette piste.'
        return 'Vous repérez le numéro de livraison sous la tache humide. Il correspond au dépôt du quai, et la photographie conserve clairement la trace trouvée sur la poignée. Vous disposez maintenant d’une référence précise à présenter au responsable.\n\nL’horlogère vous tend le bordereau ; le registre permettra de retrouver le nom du destinataire sans recommencer cette recherche.'
    if 'Speech/action text:' in prompt:
        return 'L’atelier est ouvert. La propriétaire vous indique le bureau du dépôt à gauche de la grande porte, puis vous laisse examiner la mallette. La photographie montre toujours la trace humide sur la poignée ; elle peut servir de référence.'
    return 'Une auberge accueille les voyageurs à la tombée du jour. Vous pouvez vous installer et échanger avec vos compagnons.'


def transport(request, *, timeout):
    url=request.full_url
    if not url.startswith('https://api.openai.com/v1/'):
        raise AssertionError('External network forbidden by QA fixture')
    if request.get_header('Authorization')!='Bearer lot10-local-qa-key':
        raise HTTPError(url,401,'Unauthorized',{},io.BytesIO(b'{}'))
    if url.endswith('/models'):
        data={'data':[{'id':name} for name in ('gpt-qa-mini','gpt-qa-audio','text-embedding-3-small')]}
    elif url.endswith('/embeddings'):
        body=json.loads(request.data);data={'data':[{'index':i,'embedding':[1.,.5,.2]} for i,_ in enumerate(body.get('input',[]))]}
    elif url.endswith('/chat/completions'):
        body=json.loads(request.data);text=answer(body.get('messages',[]))
        if body.get('stream'):
            chunk={'choices':[{'delta':{'content':text}}]}
            return io.BytesIO(('data: '+json.dumps(chunk)+'\n\ndata: [DONE]\n\n').encode())
        data={'choices':[{'message':{'content':text}}]}
    else: raise AssertionError('Unexpected provider path')
    return io.BytesIO(json.dumps(data).encode())

providers._urlopen=transport
if __name__=='__main__':uvicorn.run(app,host='127.0.0.1',port=int(sys.argv[1]),log_level='warning')
