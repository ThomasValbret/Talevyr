"""Live OpenAI chat calls for the creative-pilot prompt suites. Full bodies kept."""
import json, sys
from urllib import request, error

SECRET = '/home/work/.sec/.yek'
URL = 'https://api.openai.com/v1/chat/completions'


def load_key(name='OPENAI_API_KEY', section='talevyr'):
    current = ''
    found = ''
    matched = ''
    for line in open(SECRET, encoding='utf-8', errors='replace'):
        stripped = line.strip()
        if not stripped:
            continue
        if '=' in stripped and stripped.split('=', 1)[0].strip().replace('_', '').isalnum():
            key, _, value = stripped.partition('=')
            if key.strip() == name and section in current.lower():
                found = value.strip().strip('"').strip("'")
                matched = current
        else:
            current = stripped.rstrip(':').strip()
    print(f'section: {matched!r} | {name}: {"oui" if found else "NON"} | longueur: {len(found)}')
    assert found, f'{name} introuvable sous {section}'
    return found


def main():
    request_file, response_file, model = sys.argv[1], sys.argv[2], sys.argv[3]
    temperature = float(sys.argv[4]) if len(sys.argv) > 4 else 0.2
    key = load_key()
    prompt = open(request_file, encoding='utf-8').read()
    payload = {'model': model, 'messages': [{'role': 'user', 'content': prompt}],
               'temperature': temperature, 'max_completion_tokens': 8192}
    req = request.Request(URL, data=json.dumps(payload).encode(),
                          headers={'Content-Type': 'application/json', 'Authorization': 'Bearer ' + key})
    try:
        with request.urlopen(req, timeout=600) as r:
            body = json.load(r)
    except error.HTTPError as e:
        print('HTTP', e.code, e.read().decode('utf-8', 'replace')[:300]); raise SystemExit(1)
    json.dump(body, open(response_file + '.body.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    choice = body['choices'][0]
    content = str(choice['message'].get('content') or '')
    open(response_file, 'w', encoding='utf-8').write(content)
    usage = body.get('usage') or {}
    print(f"live OK :: mod={body.get('model')} finish={choice.get('finish_reason')} "
          f"tokens={usage.get('total_tokens')} raisonnement={usage.get('completion_tokens_details', {}).get('reasoning_tokens')} "
          f"sortie={len(content)} car.")


if __name__ == '__main__':
    main()
