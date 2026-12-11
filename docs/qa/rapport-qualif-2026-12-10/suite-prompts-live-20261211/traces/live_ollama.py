"""Live Ollama Cloud calls for the creative-pilot prompt suites.
Keeps every trace: full response bodies (inferences included). Never prints keys.
Usage:
  live_ollama.py list
  live_ollama.py call <request_file> <response_file> <model> [temperature]
"""
import json, sys
from urllib import request, error

SECRET = '/home/work/.sec/.yek'
BASE = 'https://ollama.com/api'


def load_key(name='OLLAMA_API_KEY', section='talevyr'):
    current = ''
    found = ''
    matched = ''
    for line in open(SECRET, encoding='utf-8', errors='replace'):
        stripped = line.strip()
        if not stripped:
            continue
        if '=' in stripped and stripped.split('=', 1)[0].strip().replace('_', '').isalnum():
            key, _, value = stripped.partition('=')
            key = key.strip()
            if key == name and section in current.lower():
                found = value.strip().strip('"').strip("'")
                matched = current
        elif ':' not in stripped.split('=', 1)[0] or not any(c == '=' for c in stripped):
            current = stripped.rstrip(':').strip()
    print(f'section retenue: {matched!r} (cible: {section}) | {name} présente: {"oui" if found else "NON"} | longueur: {len(found)}')
    assert found, f'{name} introuvable sous {section}'
    return found


def call(path, payload, key, timeout=600):
    req = request.Request(path, data=json.dumps(payload).encode(),
                          headers={'Content-Type': 'application/json', 'Authorization': 'Bearer ' + key})
    with request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def main():
    key = load_key()
    if sys.argv[1] == 'list':
        body = call(BASE + '/tags', {'limit': 100}, key) if False else None
        req = request.Request(BASE + '/tags', headers={'Authorization': 'Bearer ' + key})
        with request.urlopen(req, timeout=60) as r:
            body = json.load(r)
        models = [m.get('name') for m in body.get('models', [])]
        print(f'{len(models)} modèles: ' + ', '.join(models))
        return
    request_file, response_file, model = sys.argv[2], sys.argv[3], sys.argv[4]
    temperature = float(sys.argv[5]) if len(sys.argv) > 5 else 0.2
    prompt = open(request_file, encoding='utf-8').read()
    payload = {'model': model, 'stream': False, 'format': 'json', 'think': False,
               'messages': [{'role': 'user', 'content': prompt}],
               'options': {'temperature': temperature, 'num_predict': 8192}}
    try:
        body = call(BASE + '/chat', payload, key)
    except error.HTTPError as e:
        print('HTTP', e.code, e.read().decode('utf-8', 'replace')[:300]); raise SystemExit(1)
    json.dump(body, open(response_file + '.body.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    message = body.get('message') or {}
    content = str(message.get('content') or '')
    thinking = str(message.get('thinking') or '')
    open(response_file, 'w', encoding='utf-8').write(content)
    if thinking:
        open(response_file + '.thinking.txt', 'w', encoding='utf-8').write(thinking)
    print(f"live OK :: mod={body.get('model')} done={body.get('done')} "
          f"eval={body.get('eval_count')}/{body.get('prompt_eval_count')} "
          f"durée={body.get('total_duration', 0)/1e9:.1f}s sortie={len(content)} car. inférence={len(thinking)} car.")


if __name__ == '__main__':
    main()
