"""Control-plane identities and present authority, deliberately outside fiction saves."""
import hashlib,json,os,re,secrets,sqlite3,time,uuid
from contextlib import contextmanager
from pathlib import Path
from fastapi import HTTPException
ROOT=Path(os.environ.get('TALEVYR_BETA_ROOT','/var/lib/talevyr-beta'))
SPACES_ROOT=Path(os.environ.get('TALEVYR_BETA_SPACES','/var/lib/talevyr-beta-spaces'))
def uid():return str(uuid.uuid4())
def digest(v):return hashlib.sha256(v.encode()).hexdigest()
@contextmanager
def db():
    ROOT.mkdir(parents=True,exist_ok=True,mode=0o700)
    c=sqlite3.connect(str(ROOT/'control.sqlite'),timeout=30);c.row_factory=sqlite3.Row;c.execute('PRAGMA foreign_keys=ON');c.execute('PRAGMA busy_timeout=30000')
    try:yield c;c.commit()
    except BaseException:c.rollback();raise
    finally:c.close()
def init():
    with db() as c:
        c.executescript('''
        CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY,name TEXT UNIQUE COLLATE NOCASE,pwh TEXT,status TEXT,level TEXT,super INTEGER DEFAULT 0,synthetic INTEGER DEFAULT 0,preferences TEXT DEFAULT '{}');
        CREATE TABLE IF NOT EXISTS sessions(hash TEXT PRIMARY KEY,user TEXT REFERENCES users(id),csrf TEXT,expires REAL,revoked INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS codes(hash TEXT PRIMARY KEY,kind TEXT,target TEXT,level TEXT,space TEXT,expires REAL,remaining INTEGER,revoked INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS spaces(id TEXT PRIMARY KEY,owner TEXT UNIQUE REFERENCES users(id),name TEXT,status TEXT,error TEXT DEFAULT '',image TEXT DEFAULT '',synthetic INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS memberships(space TEXT REFERENCES spaces(id),user TEXT REFERENCES users(id),role TEXT,active INTEGER DEFAULT 1,PRIMARY KEY(space,user));
        CREATE TABLE IF NOT EXISTS parties(id TEXT PRIMARY KEY,space TEXT REFERENCES spaces(id),name TEXT,native TEXT,op TEXT,join_code TEXT,status TEXT,created_by TEXT,request_id TEXT,UNIQUE(space,request_id));
        CREATE TABLE IF NOT EXISTS party_setup(party TEXT PRIMARY KEY REFERENCES parties(id),payload TEXT);
        CREATE TABLE IF NOT EXISTS party_sources(party TEXT REFERENCES parties(id),native TEXT,PRIMARY KEY(party,native));
        CREATE TABLE IF NOT EXISTS party_policy(party TEXT PRIMARY KEY REFERENCES parties(id),cost_sharing INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS participants(party TEXT REFERENCES parties(id),user TEXT REFERENCES users(id),active INTEGER DEFAULT 1,seat TEXT DEFAULT '',actor TEXT DEFAULT '',cap TEXT DEFAULT '',PRIMARY KEY(party,user));
        CREATE TABLE IF NOT EXISTS gm(party TEXT REFERENCES parties(id),user TEXT REFERENCES users(id),active INTEGER,PRIMARY KEY(party,user));
        CREATE TABLE IF NOT EXISTS saves(id TEXT PRIMARY KEY,party TEXT REFERENCES parties(id),native TEXT,slot TEXT,created REAL);
        CREATE TABLE IF NOT EXISTS events(id TEXT PRIMARY KEY,at REAL,user TEXT,space TEXT,party TEXT,kind TEXT,payload TEXT);
        CREATE TABLE IF NOT EXISTS membership_state(space TEXT,user TEXT,status TEXT,PRIMARY KEY(space,user));
        CREATE TABLE IF NOT EXISTS party_operations(party TEXT,command TEXT,kind TEXT,native TEXT,user TEXT,payload TEXT,status TEXT,result TEXT,error TEXT,plan TEXT DEFAULT '{}',PRIMARY KEY(party,command));
        CREATE TABLE IF NOT EXISTS save_bindings(save TEXT,user TEXT,seat TEXT,actor TEXT,PRIMARY KEY(save,user));
        CREATE TABLE IF NOT EXISTS participant_state(party TEXT,user TEXT,status TEXT,PRIMARY KEY(party,user));
        CREATE TABLE IF NOT EXISTS rate(key TEXT PRIMARY KEY,start REAL,count INTEGER);
        ''')
        c.execute("INSERT OR IGNORE INTO party_sources SELECT id,native FROM parties WHERE native!=''")
        from beta.contributions import ensure_schema
        ensure_schema(c)
def password(value):
    if not 12<=len(value)<=256:raise HTTPException(422,'Mot de passe : 12 à 256 caractères.')
    salt=secrets.token_bytes(16);return salt.hex()+':'+hashlib.scrypt(value.encode(),salt=salt,n=16384,r=8,p=1,dklen=64).hex()
def verify(value,encoded):
    try:
        salt,expected=encoded.split(':');actual=hashlib.scrypt(value.encode(),salt=bytes.fromhex(salt),n=16384,r=8,p=1,dklen=64).hex();return secrets.compare_digest(actual,expected)
    except (AttributeError,ValueError):return False
def public(u):return {k:u[k] for k in ['id','name','status','level','super','synthetic','preferences']}
def event(c,user,kind,space='',party='',payload=None):
    # Whitelisted metadata, never request bodies, codes, passwords, cookies or capabilities.
    c.execute('INSERT INTO events VALUES (?,?,?,?,?,?,?)',(uid(),time.time(),user,space,party,kind,json.dumps(payload or {})))
def throttle(key,limit=12,window=900):
    with db() as c:
        c.execute('BEGIN IMMEDIATE');r=c.execute('SELECT * FROM rate WHERE key=?',(key,)).fetchone();now=time.time()
        n=(r['count']+1) if r and now-r['start']<window else 1;start=r['start'] if r and now-r['start']<window else now
        c.execute('INSERT OR REPLACE INTO rate VALUES (?,?,?)',(key,start,n))
    if n>limit:raise HTTPException(429,'Trop de tentatives. Réessayez plus tard.')
def issue_code(c,kind,target='',level='player',space='',hours=24):
    if level not in ['player','manager']:raise HTTPException(422,'Statut interdit pour une invitation.')
    if not 1<=hours<=720:raise HTTPException(422,'Expiration : 1 à 720 heures.')
    if kind in ['activation','recovery']:c.execute("UPDATE codes SET revoked=1 WHERE target=? AND kind IN ('activation','recovery')",(target,))
    token=secrets.token_urlsafe(32);c.execute('INSERT INTO codes VALUES (?,?,?,?,?,?,?,0)',(digest(token),kind,target,level,space,time.time()+hours*3600,1));return token
def consume(c,token,kind):
    r=c.execute('SELECT * FROM codes WHERE hash=? AND kind=?',(digest(token),kind)).fetchone()
    if not r or r['revoked'] or r['remaining']<1 or r['expires']<time.time():raise HTTPException(403,'Code invalide, expiré, révoqué ou déjà utilisé.')
    c.execute('UPDATE codes SET remaining=remaining-1 WHERE hash=? AND remaining>0',(r['hash'],));return r
def register(name,pw,invitation=''):
    if not re.fullmatch('[a-zA-Z0-9_.-]{3,40}',name):raise HTTPException(422,'Identifiant : 3 à 40 caractères simples.')
    pwh=password(pw)
    with db() as c:
        c.execute('BEGIN IMMEDIATE');grant=consume(c,invitation,'invite') if invitation else None
        ident=uid()
        try:c.execute('INSERT INTO users(id,name,pwh,status,level) VALUES (?,?,?,?,?)',(ident,name,pwh,'active' if grant else 'pending',grant['level'] if grant else 'player'))
        except sqlite3.IntegrityError:raise HTTPException(409,'Identifiant indisponible.')
        if grant and grant['space']:c.execute('INSERT INTO memberships VALUES (?,?,?,1)',(grant['space'],ident,'player'))
        event(c,ident,'registration');return public(c.execute('SELECT * FROM users WHERE id=?',(ident,)).fetchone())
def login(name,pw):
    with db() as c:
        u=c.execute('SELECT * FROM users WHERE name=? COLLATE NOCASE',(name,)).fetchone()
        if not u or not verify(pw,u['pwh']) or u['status'] in ('suspended','activation'):raise HTTPException(401,'Connexion refusée.')
        token=secrets.token_urlsafe(36);csrf=secrets.token_urlsafe(32);c.execute('INSERT INTO sessions VALUES (?,?,?,?,0)',(digest(token),u['id'],csrf,time.time()+43200));event(c,u['id'],'login');return token,csrf,public(u)
def identity(token):
    with db() as c:
        r=c.execute('SELECT s.hash AS _session,s.csrf,s.expires,s.revoked,u.* FROM sessions s JOIN users u ON u.id=s.user WHERE s.hash=?',(digest(token),)).fetchone()
        if not r or r['revoked'] or r['expires']<time.time() or r['status']=='suspended':raise HTTPException(401,'Session expirée ou révoquée.')
        return dict(r)
def active(u):
    if u['status']!='active':raise HTTPException(403,'Votre compte attend sa validation.')
def current(c,u):
    row=c.execute('SELECT * FROM users WHERE id=?',(u['id'],)).fetchone()
    if not row:raise HTTPException(401,'Compte indisponible.')
    if u.get('_session'):
        session=c.execute('SELECT revoked,expires FROM sessions WHERE hash=?',(u['_session'],)).fetchone()
        if not session or session['revoked'] or session['expires']<time.time():raise HTTPException(401,'Session révoquée.')
    fresh=dict(row);active(fresh);return fresh

def membership(c,u,space,organize=False):
    u=current(c,u);m=c.execute('SELECT * FROM memberships WHERE space=? AND user=? AND active=1',(space,u['id'])).fetchone()
    if not m or (organize and m['role'] not in ['owner','organizer']):raise HTTPException(403,'Accès à cet espace refusé.')
    if organize and m['role']=='owner' and u['level']!='manager':raise HTTPException(403,'Habilitation gestionnaire retirée.')
    return m
def party_access(u,space,party,organize=False,play=False):
    with db() as c:
        membership(c,u,space,organize);p=c.execute('SELECT * FROM parties WHERE id=? AND space=?',(party,space)).fetchone()
        if not p:raise HTTPException(404,'Partie introuvable dans cet espace.')
        member=c.execute('SELECT * FROM participants WHERE party=? AND user=? AND active=1',(party,u['id'])).fetchone()
        if play and not member:raise HTTPException(403,'Vous ne participez pas à cette partie.')
        if not organize and not play:
            if not member:membership(c,u,space,True)
        return dict(p),dict(member) if member else None
def require_party_gm(c,u,space,party):
    """Narrative authority is a party grant, not space ownership."""
    membership(c,u,space)
    if not c.execute('SELECT 1 FROM gm WHERE party=? AND user=? AND active=1',(party,u['id'])).fetchone():
        raise HTTPException(403,'Habilitation MJ distincte requise.')

def gm_party_access(u,space,party):
    with db() as c:
        require_party_gm(c,u,space,party)
        p=c.execute('SELECT * FROM parties WHERE id=? AND space=?',(party,space)).fetchone()
        if not p:raise HTTPException(404,'Partie introuvable dans cet espace.')
        return dict(p),None

def reserve_quentin(destination):
    """Root-only administrative CLI; never exposed as an HTTP bootstrap."""
    with db() as c:
        c.execute('BEGIN IMMEDIATE');u=c.execute('SELECT * FROM users WHERE name=?',('quentin',)).fetchone()
        if u:
            if not u['super']:raise RuntimeError('Nom réservé occupé : aucune élévation automatique.')
            (ROOT/'owner-id').write_text(u['id']);(ROOT/'owner-id').chmod(0o640)
            return public(u),False
        ident=uid();c.execute("INSERT INTO users(id,name,status,level,super) VALUES (?,?,'activation','manager',1)",(ident,'quentin'));token=issue_code(c,'activation',ident,'manager',hours=168)
        path=Path(destination);path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        with path.open('x') as f:f.write(token)
        path.chmod(0o600);(ROOT/'owner-id').write_text(ident);(ROOT/'owner-id').chmod(0o640);event(c,ident,'superadmin_reserved');return public(c.execute('SELECT * FROM users WHERE id=?',(ident,)).fetchone()),True

def configured():
    try:
        ident=(ROOT/'owner-id').read_text().strip()
        uuid.UUID(ident)
        with db() as c:r=c.execute('SELECT super FROM users WHERE id=?',(ident,)).fetchone()
        return bool(r and r['super']==1)
    except (OSError,ValueError,sqlite3.Error):return False
