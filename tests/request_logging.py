"""Real HTTP checks for access logs on the local test instance (port 8082)."""
import json
from pathlib import Path
import time
import urllib.error
import urllib.request
import uuid

root = Path(__file__).resolve().parents[1]
base = 'http://127.0.0.1:8082/API_Calificaciones/api'
marker = 'PRIVATE_' + uuid.uuid4().hex
cases = [
    ('GET', '/salud', None, 200),
    ('GET', '/alumnos', None, 401),
    ('OPTIONS', '/calificaciones', None, 204),
    ('POST', '/auth/login', json.dumps({'password': marker}).encode(), 400),
    ('POST', '/auth/login', (marker * 600).encode(), 413),
]
expected = {}
for method, path, body, status in cases:
    req = urllib.request.Request(base + path + '?secret=' + marker, data=body,
                                 method=method, headers={
                                     'Content-Type': 'application/json',
                                     'Authorization': 'Bearer ' + marker,
                                     'Cookie': 'private=' + marker})
    try:
        response = urllib.request.urlopen(req, timeout=20)
    except urllib.error.HTTPError as error:
        response = error
    with response:
        assert response.status == status, (path, response.status)
        request_id = response.headers['X-Request-ID']
        assert str(uuid.UUID(request_id)) == request_id
        assert request_id not in expected
        expected[request_id] = (method, '/API_Calificaciones/api' + path, status)
        response.read()

log_path = root / '.local/tomcat-calificaciones_test/logs/stdout.log'
for attempt in range(30):
    text = log_path.read_text(encoding='utf-8')
    entries = [json.loads(line) for line in text.splitlines() if line.startswith('{')]
    matches = [e for e in entries if e.get('requestId') in expected]
    if len(matches) >= len(expected):
        break
    time.sleep(0.1)
assert len(matches) == len(expected), 'Each request must have exactly one access log'
assert marker not in text, 'Private request data leaked into stdout'
for entry in matches:
    assert (entry['method'], entry['path'], entry['status']) == expected[entry['requestId']]
    assert entry['event'] == 'http_request'
    assert isinstance(entry['durationMs'], int) and entry['durationMs'] >= 0
    assert entry['timestamp'].endswith('Z')
print('PASS: 5 HTTP cases, unique correlation IDs, correct status/timing, no query/body/header secrets in access logs.')
