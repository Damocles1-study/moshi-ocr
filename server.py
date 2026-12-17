"""Loopback only. No file uploads are persisted."""
import json, mimetypes, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import engine
from export_docx import document

WEB=Path(__file__).resolve().parent/'web'
gate=threading.Lock()
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass

    def reply(self,data,status=200,mime='application/json'):
        if not isinstance(data,bytes):
            data=json.dumps(data,ensure_ascii=False,allow_nan=False).encode()
        self.send_response(status)
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Content-Type',mime)
        self.send_header('Cache-Control','no-store' if 'json' in mime else 'no-cache')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'")
        self.end_headers()
        self.wfile.write(data)

    def valid(self):
        return self.headers.get('Host')==f'127.0.0.1:{self.server.server_port}'

    def do_GET(self):
        if not self.valid(): return self.reply({},403)
        name=self.path.split('?')[0].lstrip('/') or 'index.html'
        if name=='health':return self.reply({'engine':'moshi-local-1'})
        if name not in {p.name for p in WEB.iterdir() if p.is_file() and not p.name.startswith('.')}:
            return self.reply({},404)
        self.reply((WEB/name).read_bytes(),200,mimetypes.guess_type(name)[0] or 'application/octet-stream')

    def do_POST(self):
        if not self.valid() or self.path not in ('/recognize','/region','/word') or self.headers.get('X-Moshi')!='local':
            return self.reply({},403)
        try: length=int(self.headers.get('Content-Length','0'))
        except ValueError: return self.reply({},400)
        if not 0<length<=25*1024**2:return self.reply({'error':'图片需在 25 MB 以内'},413)
        if not gate.acquire(False):return self.reply({'error':'另一张图片正在识别，请稍后重试'},429)
        try:
            try:
                data=self.rfile.read(length)
                if self.path=='/word':
                    return self.reply(document(data.decode('utf-8')),200,'application/vnd.openxmlformats-officedocument.wordprocessingml.document')
                result=engine.region(data) if self.path=='/region' else engine.analyze(data)
            except ValueError as e:return self.reply({'error':str(e)},400)
            except Exception as e:
                print(type(e),str(e),file=sys.stderr)
                return self.reply({'error':'无法处理这张图片，请尝试清晰的 JPG 或 PNG 图片'},400)
            self.reply(result)
        finally: gate.release()

if __name__=='__main__':
    port=int(sys.argv[1]) if len(sys.argv)>1 else 18761
    httpd=ThreadingHTTPServer(('127.0.0.1',port),Handler)
    print(f'http://127.0.0.1:{httpd.server_port}',flush=True)
    httpd.serve_forever()
