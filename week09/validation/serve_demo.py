"""Run the actual application with an isolated in-memory H2 DB for Swagger evidence."""
from pathlib import Path
import functools
import http.server
import json
import os
import secrets
import shutil
import socket
import subprocess
import threading
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
runtime = ROOT / '.validation-runtime'
runtime.mkdir(exist_ok=True)
stop = runtime / 'stop'
stop.unlink(missing_ok=True)
for port in (18089,18090):
    with socket.socket() as sock: sock.bind(('127.0.0.1',port))
java = str(Path(os.environ['JAVA_HOME']) / 'bin/java.exe') if os.environ.get('JAVA_HOME') else shutil.which('java')
classpath = (ROOT / 'build/demo-classpath.txt').read_text(encoding='utf-8')
log = (runtime / 'server.log').open('wb')
env = dict(os.environ, JWT_SECRET=secrets.token_urlsafe(48))
app = subprocess.Popen([java,'-cp',classpath,'com.umc.movie.MovieApplication',
    f'--spring.config.location=file:{(ROOT / "src/test/resources/application.yml").as_posix()}',
    '--server.port=18089','--server.address=127.0.0.1'],env=env,stdout=log,stderr=log,creationflags=subprocess.CREATE_NO_WINDOW)
class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server = http.server.ThreadingHTTPServer(('127.0.0.1',18090),functools.partial(QuietHandler,directory=str(ROOT)))
threading.Thread(target=server.serve_forever,daemon=True).start()
def post(path,body):
    request=urllib.request.Request('http://127.0.0.1:18089'+path,data=json.dumps(body,ensure_ascii=False).encode(),headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(request,timeout=15) as response:return json.load(response)
try:
    for _ in range(100):
        if app.poll() is not None:raise RuntimeError((runtime/'server.log').read_text(errors='replace'))
        try:
            with urllib.request.urlopen('http://127.0.0.1:18089/v3/api-docs',timeout=3) as response:
                document=json.load(response)
            break
        except (OSError,urllib.error.URLError):time.sleep(.4)
    else:raise RuntimeError('Swagger startup timed out')
    assert len(document['paths'])>=10
    for path,methods in document['paths'].items():
        for method,operation in methods.items():
            if method not in ('get','post','patch','delete'):continue
            assert operation.get('summary'), (path,method)
            protected=path.startswith(('/favorites','/ratings','/movie-records')) or path=='/members/me'
            assert bool(operation.get('security'))==protected,(path,method)
            assert not any(p['name']=='memberId' for p in operation.get('parameters',[])) or not protected
    post('/members',{'email':'challenger@umc.com','password':'Umc1234!','nickname':'영화조아'})
    token=post('/auth/login',{'email':'challenger@umc.com','password':'Umc1234!'})['result']['accessToken']
    (runtime/'demo-token.txt').write_text(token,encoding='utf-8')
    (ROOT/'results/openapi.json').write_text(json.dumps(document,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('READY: Swagger http://localhost:18089/swagger-ui.html; reports http://localhost:18090/results/',flush=True)
    while not stop.exists():
        if app.poll() is not None:raise RuntimeError('Application stopped unexpectedly')
        time.sleep(.5)
finally:
    app.terminate()
    app.wait(timeout=20)
    server.shutdown()
    log.close()
    print('Demo application and report server stopped.',flush=True)
