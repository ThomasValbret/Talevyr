"""QA only: production HTTP app, with external model transport replaced offline.

Never imported by the application. The test runner supplies isolated DB/vault paths.
"""
import io
import json
import sys
from urllib.error import HTTPError

import uvicorn
from branch_demo import providers
from main import app


def offline_transport(request, *, timeout):
    url = request.full_url
    if url.startswith('https://api.openai.com/v1/'):
        if request.get_header('Authorization') != 'Bearer lot9-fake-key-not-a-real-secret':
            raise HTTPError(url, 401, 'Unauthorized', {}, io.BytesIO(b'{"error":{"message":"Invalid API key"}}'))
        if url.endswith('/models'):
            payload = {'data': [{'id': 'gpt-qa-mini'}, {'id': 'gpt-qa-other'}, {'id': 'text-embedding-3-small'}]}
        elif url.endswith('/chat/completions'):
            payload = {'choices': [{'message': {'content': 'Une auberge accueille les voyageurs à la tombée du jour.'}}]}
        else:
            raise AssertionError('Unexpected provider path: ' + url)
    elif url in {'http://localhost:11434/api/tags', 'http://127.0.0.1:11434/api/tags'}:
        payload = {'models': [{'name': 'local-qa'}]}
    else:
        raise AssertionError('QA forbids unexpected outbound calls: ' + url)
    return io.BytesIO(json.dumps(payload).encode())


providers._urlopen = offline_transport
if __name__ == '__main__':
    uvicorn.run(app, host='127.0.0.1', port=int(sys.argv[1]), log_level='warning')
