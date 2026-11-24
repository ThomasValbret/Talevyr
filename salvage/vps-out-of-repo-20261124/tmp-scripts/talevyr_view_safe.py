import json,os,subprocess
s=json.load(open('/var/tmp/talevyr-recipe-sf.json')); e=os.environ.copy();e['TALEVYR_TABLE_TOKEN']=s['playerCapability']['token']
r=subprocess.run(['/opt/Talevyr/.venv/bin/python','talevyr_console.py','--server','http://127.0.0.1:8000','--session',s['sessionId'],'--actor',s['actorId'],'--command','/voir','--json'],env=e,capture_output=True,text=True,timeout=30)
d=json.loads(r.stdout); st=d.get('state',{}); print('state keys',list(st)); print('view keys',list(d.get('view',{})))
for k,v in st.items():
 if isinstance(v,list): print('list',k,len(v), 'itemkeys',list(v[-1])[:12] if v and isinstance(v[-1],dict) else '')
print('turn',st.get('turn'), 'scene',str(st.get('scene',{}))[:300])
print('round',str(st.get('round',{}))[:1000])
