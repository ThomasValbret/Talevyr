import json,os,subprocess,sys
p='/var/tmp/talevyr-recipe-sf.json'; s=json.load(open(p)); env=os.environ.copy(); env['TALEVYR_TABLE_TOKEN']=s['playerCapability']['token']
r=subprocess.run(['/opt/Talevyr/.venv/bin/python','talevyr_console.py','--server','http://127.0.0.1:8000','--session',s['sessionId'],'--actor',s['actorId'],'--command',sys.argv[1],'--json'],env=env,capture_output=True,text=True,timeout=240)
print('exit',r.returncode)
try:
 d=json.loads(r.stdout); st=d.get('state',{}); v=d.get('view',{}); print('revision',d.get('authority',{}).get('revision'),'history',len(st.get('history',[])))
 for h in st.get('history',[])[-4:]: print(h.get('speaker'),h.get('type'),str(h.get('text',''))[:900])
 print('location',st.get('scene',{}).get('location')); print('pendingRolls', [{k:x.get(k) for k in ('id','formula','reason','stat','skill','difficulty','actorId')} for x in v.get('pendingRollRequests',[])])
 print('turnLoop',str(v.get('turnLoop',{}))[:500]);
except Exception: print('unreadable result',r.stdout[:500])
if r.returncode: print('error',r.stderr[:800])
