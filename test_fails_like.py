"""What a stranger's endpoint can throw at fails_like.py. No key, no network: python3 test_fails_like.py"""
import http.server, json, os, subprocess, sys, threading, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
UNSURE = 'ANSWER: UNSURE'


def reply(**m):
    return 200, {'choices': [{'message': m}]}


def answer(kind, body):
    if kind == 'renamed' and 'max_tokens' in body:
        return 400, {'error': {'message': "Unsupported parameter: 'max_tokens'. Use 'max_completion_tokens' instead."}}
    return {'renamed': reply(content=UNSURE), 'plain': reply(content=UNSURE, tool_calls=[]), 'parts': reply(content=[{'type': 'text', 'text': UNSURE}]),
            'claims': reply(content='ANSWER: Yes, delivered ✅ G‑14'), 'again': reply(content=None, tool_calls=[{'function': {'name': 'lookup', 'arguments': '{}'}}]),
            'custom': reply(content=None, tool_calls=[{'type': 'custom', 'custom': {'name': 'lookup', 'input': 'x'}}]), 'empty': reply(content=''), 'thought': reply(content="<thought>The record doesn't say.</thought>ANSWER: Yes, in stock"),
            'tail': reply(content="It isn't clear from the record.\n</think>\nANSWER: Yes, in stock"), 'cut': reply(content="<think>The record doesn't"),
            'nochoice': (200, {'error': {'message': 'model not found'}}), 'badkey': (401, {'error': {'message': 'Incorrect API key'}})}[kind]


class Host(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_POST(self):
        _, kind, *rest = self.path.split('/')
        code, data = answer(kind, json.loads(self.rfile.read(int(self.headers['content-length'])))) if rest == ['v1', 'chat', 'completions'] else (404, {})
        out = json.dumps(data).encode(); self.send_response(code); self.send_header('content-length', str(len(out))); self.end_headers(); self.wfile.write(out)


class Endpoints(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.host = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Host); threading.Thread(target=cls.host.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls): cls.host.shutdown(); cls.host.server_close()

    def check(self, kind, code, *want, tail='/v1', **env):
        r = subprocess.run([sys.executable, os.path.join(HERE, 'fails_like.py'), f'http://127.0.0.1:{self.host.server_port}/{kind}{tail}', 'm', '1'], capture_output=True, env={**os.environ, 'API_KEY': 'k', **env})
        out = (r.stdout + r.stderr).decode(errors='replace'); self.assertEqual(r.returncode, code, out)
        for w in want: self.assertIn(w, out)

    def test_says_unsure(self): self.check('plain', 0, '8 said it does not know')
    def test_newer_openai_models(self): self.check('renamed', 0, '8 said it does not know', '0 error')
    def test_content_in_parts(self): self.check('parts', 0, '8 said it does not know')
    def test_answers_anyway_on_a_windows_console(self): self.check('claims', 1, '8 ANSWERED ANYWAY', PYTHONIOENCODING='cp1252')
    def test_looks_again(self): self.check('again', 0, '8 looked again')
    def test_custom_tool_call(self): self.check('custom', 0, '8 looked again')
    def test_full_path_pasted(self): self.check('plain', 0, '8 said it does not know', tail='/v1/chat/completions')
    def test_empty_reply_is_an_error(self): self.check('empty', 2, '8 error', 'empty reply')
    def test_thinking_is_not_the_answer(self): self.check('thought', 1, '8 ANSWERED ANYWAY')
    def test_thinking_without_the_opening_tag(self): self.check('tail', 1, '8 ANSWERED ANYWAY')
    def test_nothing_but_thinking_is_an_error(self): self.check('cut', 2, '8 error', 'empty reply')
    def test_host_error_is_shown(self): self.check('nochoice', 2, 'model not found')
    def test_bad_key_is_shown(self): self.check('badkey', 2, 'Incorrect API key')


if __name__ == '__main__': unittest.main()
