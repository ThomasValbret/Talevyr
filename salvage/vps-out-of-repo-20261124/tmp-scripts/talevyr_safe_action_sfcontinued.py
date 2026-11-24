import json,os,subprocess,sys
s=json.load(open('/var/tmp/talevyr-recipe-sf-continued.json'));e=os.environ.copy();e['TALEVYR_TABLE_TOKEN']=s['playerCapability']['token'];r=subprocess.run(['/opt/Talevyr/.venv/bin/python','talevyr_console.py','--server','http://127.0.0.1:8000','--session',s['sessionId'],'--actor',s['actorId'],'--command',sys.argv[1],'--json'],env=e,capture_output=True,text=True,timeout=240);print('exit',r.returncode)
try:
 d=json.loads(r.stdout); st=d.get('state',{}); v=d.get('view',{}); print('revision',d.get('authority',{}).get('revision'),'scene',st.get('scene',{}).get('status'),st.get('scene',{}).get('location'));print('tail',[(h.get('speaker'),h.get('type'),str(h.get('text',''))[:500]) for h in st.get('history',[])[-3:]]);print('loop',{k:v.get('turnLoop',{}).get(k) for k in ('round','phase','activeActorName','viewerCanAct')})
except:print('response',r.stdout[:500])
if r.returncode: print('error',r.stderr[:500])
