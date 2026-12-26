"""Local document reader and field-note service."""
import hashlib
import html
from html.parser import HTMLParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import secrets
import subprocess
import threading
import webbrowser
import action_items

class Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.hidden = 0
    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style'):
            self.hidden += 1
        elif tag in ('p', 'div', 'br', 'h1', 'h2', 'h3', 'li', 'tr'):
            self.parts.append('\n')
    def handle_endtag(self, tag):
        if tag in ('script', 'style') and self.hidden:
            self.hidden -= 1
    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)

def files(root):
    result = []
    for directory in ('sources', 'editions', 'deliverables'):
        for file in (root / directory).rglob('*'):
            if file.is_file() and not file.is_symlink() and file.suffix.lower() in ('.pdf', '.txt', '.md', '.html'):
                # Reject symlinked parent directories too.
                if file.resolve().is_relative_to((root / directory).resolve()):
                    result.append(file.relative_to(root).as_posix())
    return sorted(result)

def document(root, name):
    if name not in files(root):
        raise ValueError('unknown document')
    path = root / name
    raw = path.read_bytes()
    if len(raw) > 50_000_000:
        raise ValueError('document exceeds 50 MB')
    if path.suffix.lower() == '.pdf':
        data = subprocess.run(['pdftotext', '-layout', str(path), '-'], capture_output=True, check=True, timeout=45).stdout.decode('utf-8', 'replace').split('\f')
        if data and not data[-1].strip():
            data.pop()
    else:
        source = raw.decode('utf-8', 'replace')
        if path.suffix.lower() == '.html':
            parser = Text(); parser.feed(source); source = ''.join(parser.parts)
        data = [source]
    return {'name': name, 'sha256': hashlib.sha256(raw).hexdigest(), 'pages': data}

def serve(root, port=0, browse=True):
    root = root.resolve()
    if not (root / 'PROJECT.md').is_file():
        raise ValueError('not a StultusAI workspace')
    lock = threading.Lock()
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args): pass
        def reply(self, code, obj, mime='application/json; charset=utf-8'):
            data = json.dumps(obj).encode() if mime.startswith('application/json') else obj
            self.send_response(code)
            for k,v in [('Content-Type',mime),('Content-Length',str(len(data))),('Cache-Control','no-store'),('X-Content-Type-Options','nosniff'),('X-Frame-Options','DENY'),('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self'; base-uri 'none'; frame-ancestors 'none'")]:
                self.send_header(k,v)
            self.end_headers(); self.wfile.write(data)
        def do_GET(self):
            from urllib.parse import urlsplit, parse_qs
            if self.headers.get('Host') != host:
                return self.reply(403, {'error':'forbidden'})
            u = urlsplit(self.path)
            try:
                if u.path == '/':
                    return self.reply(200, (Path(__file__).parent/'web/index.html').read_bytes(), 'text/html; charset=utf-8')
                if u.path in ('/app.js','/style.css','/actions.js'):
                    path = Path(__file__).parent/'web'/u.path[1:]
                    return self.reply(200, path.read_bytes(), 'text/javascript; charset=utf-8' if u.path.endswith('.js') else 'text/css; charset=utf-8')
                if u.path == '/api/actions':
                    return self.reply(200, action_items.read_all(root/'action-items'))
                if u.path == '/api/files':
                    return self.reply(200, files(root))
                if u.path == '/original':
                    name = parse_qs(u.query).get('name',[''])[0]
                    if name not in files(root): raise ValueError('unknown document')
                    path = root/name
                    # Never serve source HTML as executable content.
                    mime = 'application/pdf' if path.suffix.lower() == '.pdf' else 'text/plain; charset=utf-8'
                    return self.reply(200,path.read_bytes(),mime)
                if u.path == '/api/document':
                    return self.reply(200, document(root, parse_qs(u.query).get('name',[''])[0]))
                if u.path == '/api/notes':
                    rows = []
                    for f in sorted((root/'notes').glob('*.json')):
                        rows.append(json.loads(f.read_text(encoding='utf-8')))
                    return self.reply(200, rows)
                return self.reply(404, {'error':'not found'})
            except (ValueError, OSError, subprocess.SubprocessError) as e:
                return self.reply(400, {'error':str(e)})
        def do_POST(self):
            if self.path not in ('/api/notes','/api/actions') or self.headers.get('Host') != host or self.headers.get('Origin') != 'http://'+host or self.headers.get('Content-Type') != 'application/json':
                return self.reply(403, {'error':'forbidden'})
            try:
                n = int(self.headers.get('Content-Length','0'))
                if not 0 < n <= 131072:
                    raise ValueError('invalid size')
                request = json.loads(self.rfile.read(n))
                if not isinstance(request, dict):
                    raise ValueError('invalid body')
                with lock:
                    if self.path == '/api/actions':
                        if request.get('action') == 'create':
                            item = action_items.create(root/'action-items', request.get('item'))
                        elif request.get('action') == 'status':
                            item = action_items.disposition(root/'action-items', request.get('id'), request.get('status'), request.get('note'), request.get('choice',''))
                        else: raise ValueError('unknown action')
                        return self.reply(200, item)
                    if request.get('action') == 'create':
                        text = request.get('text','')
                        if not isinstance(text,str) or not text.strip():
                            raise ValueError('note required')
                        name = request.get('source','')
                        current = document(root, name)
                        page = int(request.get('page',0))
                        if not 1 <= page <= len(current['pages']):
                            raise ValueError('invalid page')
                        quote = request.get('quote','')
                        if not isinstance(quote,str) or (quote and quote not in current['pages'][page-1]):
                            raise ValueError('selected text is not present on page')
                        if request.get('sha256') != current['sha256']:
                            raise ValueError('document changed; reload before saving')
                        import datetime
                        ident = secrets.token_hex(8)
                        item = {'id':ident, 'created':datetime.datetime.now(datetime.timezone.utc).isoformat(), 'text':text, 'source':name, 'locator':f'page {page}', 'quote':quote, 'sha256':current['sha256'], 'events':[]}
                        with (root/'notes'/f'{ident}.json').open('x',encoding='utf-8') as f:
                            json.dump(item,f,ensure_ascii=False,indent=2); f.write('\n')
                    elif request.get('action') == 'respond':
                        ident = request.get('id','')
                        if not isinstance(ident,str) or len(ident)!=16 or any(c not in '0123456789abcdef' for c in ident):
                            raise ValueError('invalid id')
                        path = root/'notes'/f'{ident}.json'
                        item = json.loads(path.read_text(encoding='utf-8'))
                        text = request.get('text','')
                        if not isinstance(text,str) or not text.strip():
                            raise ValueError('response required')
                        import datetime
                        item['events'].append({'time':datetime.datetime.now(datetime.timezone.utc).isoformat(),'text':text,'closed':bool(request.get('closed',False))})
                        tmp = path.with_suffix('.tmp-'+secrets.token_hex(6))
                        try:
                            tmp.write_text(json.dumps(item,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
                            os.replace(tmp,path)
                        finally:
                            tmp.unlink(missing_ok=True)
                    else:
                        raise ValueError('unknown action')
                return self.reply(200,item)
            except (ValueError, OSError, KeyError, TypeError, subprocess.SubprocessError) as e:
                return self.reply(400,{'error':str(e)})
    server = ThreadingHTTPServer(('127.0.0.1',port),Handler)
    host = f'127.0.0.1:{server.server_port}'
    print('Field notes running at http://'+host+'  (Ctrl+C to stop)',flush=True)
    if browse:
        webbrowser.open('http://'+host+'/')
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()
