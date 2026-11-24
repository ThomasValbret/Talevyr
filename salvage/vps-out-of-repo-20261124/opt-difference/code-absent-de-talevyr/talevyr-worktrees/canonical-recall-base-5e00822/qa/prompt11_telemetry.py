"""Send the already-recorded attempts through the existing schema-2 outbox."""
import os,json,sqlite3,shlex,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));R=Path('/var/lib/talevyr-prompt11');os.umask(0o077)
for line in Path('/root/.config/talevyr/chiasme-ai-cost.env').read_text().splitlines():
    if '=' not in line or line.lstrip().startswith('#'):continue
    name,value=line.split('=',1);name=name.strip().removeprefix('export ')
    if name.startswith('CHIASME_'):os.environ[name]=' '.join(shlex.split(value))
os.environ.setdefault('CHIASME_AI_COST_QUEUE_PATH','/var/lib/talevyr/ai_cost_queue.jsonl')
from qa.cost_telemetry import CostRun
with sqlite3.connect(str(R/'regie.sqlite')) as db:
    db.row_factory=sqlite3.Row;rows=[dict(x) for x in db.execute('SELECT * FROM attempts ORDER BY started,id')]
assert len(rows)<=80
run=CostRun(run_id='prompt11-20261116',runner_id='codex-vps-recipe',scenario='Campagne synthétique réellement enrichie par OpenAI; douze contributions pilotées par Codex',spool=R/'cost-outbox')
if not run.already_acked:
    for row in rows:
        p=json.loads(row['payload']);resp=p.get('response') or {};messages=(p.get('request') or {}).get('messages',[])
        run.record_attempt(attempt_id=row['id'],role=row['phase'] or 'probe',step_id=row['step'] or 'provider-validation',provider='openai',model=resp.get('model') or (p.get('request') or {}).get('model','unknown'),
            mode=resp.get('service_tier') or 'unknown',status=row['status'],provider_request_id=None,usage=p.get('usage') or resp.get('usage'),occurred_at=row['started'],
            content={'system_prompt':'\n'.join(m['content'] for m in messages if m.get('role')=='system'),'user_prompt':'\n'.join(m['content'] for m in messages if m.get('role')=='user'),'response':json.dumps(resp,ensure_ascii=False) if resp else ''})
    known=sum(row['cost'] or 0 for row in rows);held=sum(row['bound'] for row in rows if row['cost'] is None)
    run.finalize(f'''# Talevyr — Prompt 11, recette réelle et coûts

12 contributions de deux sièges humains configurés, pilotées par Codex; pas de joueurs humains indépendants. Préparation, réponses MJ/PNJ/PJ IA et une comparaison de contrat réellement exécutées avec gpt-6-luna Flex. Aucun appel supplémentaire pour les graphiques.

{len(rows)} tentatives envoyées, y compris le refus initial 401 sur une ancienne clé; usage inconnu de cette tentative, réservation maintenue. Sous-total conservateur local {known:.9f} USD; réservations {held:.9f} USD. Estimation/bornes, pas une facture. Plafond global 1 USD et 80 tentatives conservé, sans retry SDK. Les coûts des assistants de développement sont hors périmètre.

Jet réel Enquête: 10+3=13 contre 12; progression canonique +1. Déplacement de deux personnages confirmé après correction de l’amorce de preuve; autre siège conservé. Sauvegarde, redémarrage et continuité de la campagne active. La copie de slot est consultée séparément, sans réimputation de coût.

Défauts examinés: contexte de packs incohérent avec le genre demandé; contribution concurrente refusée 409 sans file; déclaration de mouvement interprétée comme parole; sortie de mouvement sans evidence rejetée avant correction; proposition clue pending pour invalid_clue_shape. Le validateur n’a pas été assoupli. Une comparaison figée n’a pas été appliquée à la campagne source. Les informations biographiques du partage local étaient déjà publiques; cette preuve ne démontre pas une messagerie distante privée.

Régie temporelle privée, exports HTML/JSON expurgés et quatre vues de coûts utilisant les mêmes tentatives durables que la garde. Partage joueur désactivé par défaut, activation/révocation serveur et navigateur vérifiées. Lectures pures sans nouvelle inférence. Traces et annotations hors mémoire fictionnelle. Production a01c4d9 inchangée; instance privée 18031 en lecture de recette, inférences suspendues après jeu.

L’API n’a pas rapporté toutes les durées de cache ni les identifiants HTTP x-request-id. Usage brut et réservations exacts restent localement dans le diagnostic protégé. Les événements transmettent les compteurs normalisés; ne pas inférer une facture à partir de ces estimations. Les détails par tentative ci-dessous conservent les correspondances run/step/attempt et les requêtes/réponses disponibles.
''',incomplete=any(row['cost'] is None for row in rows))
result=run.flush();(R/'chiasme-result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
with sqlite3.connect(str(R/'regie.sqlite')) as db:assert db.execute('SELECT count(*) FROM attempts').fetchone()[0]==len(rows)
print(json.dumps({'sent':result.get('sent'),'queued':result.get('queued'),'reason':result.get('reason'),'events':result.get('events'),'report_url':result.get('report_url'),'attempt_counter_unchanged':len(rows)}))
