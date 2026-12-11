"""Deterministic fence recovery for Ollama Cloud JSON replies (structured
outputs are silently ignored upstream, ollama/ollama#12362).
Rule, in order, documented in the sidecar:
  1. content is already a bare JSON object -> unchanged
  2. content is exactly one fenced block (```json ... ```) -> inner bytes
  3. otherwise -> substring from first { to last } (prose preamble/ending dropped)
Original bytes are never modified; extraction kind is recorded alongside.
"""
import json, re, sys

raw = open(sys.argv[1], encoding='utf-8').read()
kind = ''
try:
    value = json.loads(raw)
    kind = 'brut'
except ValueError:
    fenced = re.fullmatch(r'\s*```[A-Za-z]*\s*\n(.*?)\n?```\s*', raw, re.S)
    candidate = fenced.group(1) if fenced else raw[raw.find('{'):raw.rfind('}') + 1]
    try:
        value = json.loads(candidate)
        kind = 'bloc_balise' if fenced else 'sous_chaine_accolades'
    except ValueError:
        print('EXTRACTION IMPOSSIBLE', file=sys.stderr)
        raise SystemExit(1)
assert isinstance(value, dict), 'attendu: objet JSON'
open(sys.argv[2], 'w', encoding='utf-8').write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
open(sys.argv[2] + '.extraction.txt', 'w', encoding='utf-8').write(f'origine: {sys.argv[1]}\nméthode: {kind}\n')
print(f'extraction: {kind} -> {sys.argv[2]}')
