"""Protected local administration, activation secrets written only to an exclusive private file."""
import os,sys,json
from pathlib import Path
from beta import store as s
if __name__=='__main__':
    assert os.geteuid()==0,'Administration locale root requise';os.umask(0o077);s.init()
    if sys.argv[1]=='reserve-quentin':
        account,created=s.reserve_quentin(sys.argv[2]);print(json.dumps({'id':account['id'],'status':account['status'],'created':created,'secret_in_protected_file':True}))
    elif sys.argv[1]=='recovery':
        with s.db() as c:
            u=c.execute('SELECT * FROM users WHERE name=?',(sys.argv[2],)).fetchone();assert u
            code=s.issue_code(c,'recovery',u['id'],u['level']);c.execute('UPDATE sessions SET revoked=1 WHERE user=?',(u['id'],));s.event(c,u['id'],'local_recovery_issued')
            p=Path(sys.argv[3]);p.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
            with p.open('x') as f:f.write(code)
            p.chmod(0o600)
        print('Récupération préparée dans le fichier protégé; aucune valeur affichée.')
