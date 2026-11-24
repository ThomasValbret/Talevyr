"""Verified systemd/uvicorn factory. No public diagnostic or secrets in logs.
Data roots are configured before main is imported, including older releases.
"""
import hashlib, importlib, importlib.metadata, json, os, socket, sys, tempfile
from pathlib import Path


def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()


def create_app():
    cfg=json.loads(Path(os.environ['TALEVYR_RELEASE_CONFIG']).read_text())
    release=Path(cfg['release']).resolve(); app_root=release/'app'; data=Path(cfg['data']).resolve()
    manifest=json.loads((release/'manifest.json').read_text())
    assert data.is_dir() and not data.is_relative_to(app_root)
    assert sha(__file__)==manifest['launcher_sha256'], 'Unrecognized launcher'
    for name,digest in manifest['files'].items():
        path=app_root/name
        assert not path.is_symlink() and path.is_file() and sha(path)==digest, 'Release content changed: '+name
    assert sha(release/'requirements.lock')==manifest['requirements_sha256']
    dependencies={}
    for line in (release/'requirements.lock').read_text().splitlines():
        if not line.strip():continue
        package,version=line.split('==');actual=importlib.metadata.version(package)
        assert actual==version, 'Dependency changed: '+package
        dependencies[package]=actual
    os.environ['DB_PATH']=str(data/'db'/'langgraph_builder.db')
    os.environ['TALEVYR_CREDENTIALS_FILE']=str(data/'host-config'/'credentials.json')
    os.environ['TALEVYR_SERVER_PROFILE']='rpg'
    sys.path.insert(0,str(app_root))
    if cfg.get('offline',False):
        real_connect=socket.socket.connect
        def connect(sock,address):
            if sock.family in (socket.AF_INET,socket.AF_INET6):raise PermissionError('Recipe denies outbound network')
            return real_connect(sock,address)
        socket.socket.connect=connect
        providers=importlib.import_module('branch_demo.providers')
        def blocked(*a,**k):raise providers.ProviderCallError('Provider disabled for restored-copy qualification')
        def blocked_stream(*a,**k):
            raise providers.ProviderCallError('Provider disabled for restored-copy qualification')
            yield
        for name in ('call_chat_provider','call_embedding_provider','list_provider_models'):
            setattr(providers,name,blocked)
        providers.call_chat_provider_stream=blocked_stream
    # These are configuration roots, not substitutions of game logic.
    content=importlib.import_module('branch_demo.content');content.USER_LIBRARY_ROOT=data/'user-library'
    assets=importlib.import_module('branch_demo.character_assets');assets.USER_ROOT=data/'user-library'/'character_rosters'
    registry=importlib.import_module('core.artifact_registry');registry.REGISTRY_ROOT=data/'registry'
    main=importlib.import_module('main')
    assert main.SERVER_PROFILE=='rpg'
    names=('main','branch_demo.engine','branch_demo.router','branch_demo.memory_cluster','db.database','branch_demo.admin','branch_demo.server_instance','branch_demo.provider_credentials')
    modules={}
    for name in names:
        module=importlib.import_module(name);path=Path(module.__file__).resolve()
        assert path.is_relative_to(app_root), 'Module outside release: '+name
        assert sha(path)==manifest['files'][str(path.relative_to(app_root))]
        modules[name]={'path':str(path),'sha256':sha(path)}
    identity={'pid':os.getpid(),'uid':os.getuid(),'application_sha':manifest['application_sha'],'tree':manifest['tree'],'artifact_sha256':manifest['artifact_sha256'],'profile':main.SERVER_PROFILE,'offline':bool(cfg.get('offline')),'dependencies':dependencies,'executable':sys.executable,'module_origins':modules,'data_paths':{'database':os.environ['DB_PATH'],'credentials':os.environ['TALEVYR_CREDENTIALS_FILE'],'library':str(content.USER_LIBRARY_ROOT),'rosters':str(assets.USER_ROOT),'registry':str(registry.REGISTRY_ROOT)}}
    target=data/'identity.json';temp=target.with_suffix('.tmp');temp.write_text(json.dumps(identity,indent=2));temp.chmod(0o600);temp.replace(target)
    print('Talevyr verified release '+manifest['application_sha']+' profile=rpg pid='+str(os.getpid()),flush=True)
    return main.app
