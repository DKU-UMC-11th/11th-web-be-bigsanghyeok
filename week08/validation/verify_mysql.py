"""Verify week08 JWT authentication and rating ownership against isolated MySQL."""
from pathlib import Path
import argparse
import base64
import secrets
import datetime
import hashlib
import json
import os
import shutil
import socket
import subprocess
import tempfile
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / 'results'
BIN = Path(os.environ.get('MYSQL_BIN', 'C:/Program Files/MySQL/MySQL Server 26.7/bin'))
JAVA = str(Path(os.environ['JAVA_HOME']) / 'bin/java.exe') if os.environ.get('JAVA_HOME') else shutil.which('java')
FLAGS = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--serve', action='store_true', help='Keep the isolated API running for Postman screenshots.')
    args = parser.parse_args()
    RESULTS.mkdir(exist_ok=True)
    port = int(os.environ.get('SERVER_PORT', '18088'))
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', port))  # Never send test writes to an existing server.
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        db_port = sock.getsockname()[1]
    data = Path(tempfile.mkdtemp(prefix='umc_week08_mysql_'))
    subprocess.run([str(BIN / 'mysqld.exe'), '--no-defaults', '--initialize-insecure',
        f'--datadir={data}', '--console'], capture_output=True, check=True, timeout=120, creationflags=FLAGS)
    db_log = (data / 'server.log').open('wb')
    app_log = (RESULTS / 'server.log').open('wb')
    db = subprocess.Popen([str(BIN / 'mysqld.exe'), '--no-defaults', f'--datadir={data}',
        f'--port={db_port}', '--bind-address=127.0.0.1', '--mysqlx=OFF', '--skip-log-bin', '--console'],
        stdout=db_log, stderr=db_log, creationflags=FLAGS)
    app = None
    base = [str(BIN / 'mysql.exe'), '--no-defaults', '--no-login-paths', '--protocol=TCP',
        '--host=127.0.0.1', f'--port={db_port}', '--user=root', '--default-character-set=utf8mb4', '--batch', '--raw']

    def query(sql, database=None):
        result = subprocess.run(base + ([f'--database={database}'] if database else []),
            input=sql.encode('utf-8'), capture_output=True, timeout=30, creationflags=FLAGS)
        if result.returncode:
            raise RuntimeError(result.stderr.decode('utf-8', errors='replace'))
        return result.stdout.decode('utf-8').replace('\r\n', '\n')

    cases = []

    def request(name, method, path, body=None, status=200, token=None, raw_body=None, authorization=None):
        payload = json.dumps(body, ensure_ascii=False).encode('utf-8') if body is not None else None
        if raw_body is not None:
            payload = raw_body.encode()
        headers = {'Content-Type':'application/json'} if payload is not None else {}
        if token is not None:
            headers['Authorization'] = 'Bearer ' + token
        if authorization is not None:
            headers['Authorization'] = authorization
        req = urllib.request.Request(f'http://127.0.0.1:{port}' + path, method=method, data=payload,
            headers=headers)
        try:
            response = urllib.request.urlopen(req,timeout=10)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            raw = response.read().decode('utf-8')
            value = json.loads(raw) if raw else None
            record = {'name':name,'method':method,'url':req.full_url,'request_body':body if raw_body is None else raw_body,
                'authenticated':token is not None,'status':response.status,'response':value,'body_bytes':len(raw.encode())}
        cases.append(record)
        if response.status != status:
            (RESULTS/'failed-attempt.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        assert response.status == status, record
        if status not in (404,405) or isinstance(value,dict) and 'isSuccess' in value:
            if isinstance(value,list) or path.startswith(('/members/nickname/','/members/email/')):
                return value
            assert set(value) == {'isSuccess','code','message','result'}, record
            assert value['isSuccess'] is (status < 400), record
            if status >= 400:
                assert value['result'] is None and value['message'], record
        if status == 204:
            assert raw == '', record
        return value

    try:
        for _ in range(160):
            if db.poll() is not None:
                raise RuntimeError((data / 'server.log').read_text(errors='replace'))
            try:
                version = query('SELECT VERSION();').splitlines()[1]
                break
            except RuntimeError:
                time.sleep(.25)
        else:
            raise RuntimeError('MySQL startup timed out')
        fixtures = [ROOT / 'sql/01_schema.sql', ROOT / 'sql/02_seed.sql']
        hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in fixtures}
        query('CREATE DATABASE umc_movie CHARACTER SET utf8mb4;')
        for fixture in fixtures:
            query(fixture.read_text(encoding='utf-8'), 'umc_movie')
        env = dict(os.environ, DB_URL=f'jdbc:mysql://127.0.0.1:{db_port}/umc_movie?serverTimezone=Asia/Seoul&characterEncoding=UTF-8',
            DB_USER='root', DB_PASSWORD='', SERVER_PORT=str(port), SERVER_ADDRESS='127.0.0.1', CORS_ENABLED='true', JWT_SECRET=secrets.token_urlsafe(48), JWT_ACCESS_EXPIRATION='3600')
        app = subprocess.Popen([JAVA, '-jar', str(ROOT / 'build/libs/movie-favorite-api-0.0.1-SNAPSHOT.jar')],
            env=env, stdout=app_log, stderr=app_log, creationflags=FLAGS)
        for _ in range(160):
            if app.poll() is not None:
                raise RuntimeError((RESULTS / 'server.log').read_text(errors='replace'))
            try:
                with urllib.request.urlopen(f'http://127.0.0.1:{port}/members/1/ratings', timeout=2):
                    break
            except (OSError, urllib.error.URLError):
                time.sleep(.5)
        else:
            raise RuntimeError('Spring startup timed out')

        def count(table):
            return int(query(f'SELECT COUNT(*) FROM {table};','umc_movie').splitlines()[1])

        for email,nickname in [('a08@example.com','팔주차A'),('b08@example.com','팔주차B')]:
            request('회원가입','POST','/members',{'email':email,'password':'Movie123!','nickname':nickname},201)
        token_a=request('A 로그인','POST','/auth/login',{'email':'a08@example.com','password':'Movie123!'})['result']['accessToken']
        token_b=request('B 로그인','POST','/auth/login',{'email':'b08@example.com','password':'Movie123!'})['result']['accessToken']
        assert request('빈 즐겨찾기 목록','GET','/favorites',token=token_a)['result']==[]
        assert request('등록 전 여부','GET','/favorites/550',token=token_a)['result']=={'isFavorite':False}
        assert request('인증 없이 등록','POST','/favorites',{'movieId':550},401)['code']=='AUTH401_2'
        created=request('즐겨찾기 등록','POST','/favorites',{'movieId':550},201,token=token_a)['result']
        assert created['movieId']==550 and created['favoriteId'] and created['createdAt']
        before=count('favorite')
        assert request('중복 즐겨찾기','POST','/favorites',{'movieId':550},409,token=token_a)['code']=='FAVORITE409_1'
        assert count('favorite')==before
        assert request('등록 후 여부','GET','/favorites/550',token=token_a)['result']=={'isFavorite':True}
        assert len(request('내 목록','GET','/favorites',token=token_a)['result'])==1
        assert request('B 목록 분리','GET','/favorites',token=token_b)['result']==[]
        assert request('B 여부 분리','GET','/favorites/550',token=token_b)['result']=={'isFavorite':False}
        assert request('B가 A 즐겨찾기 해제 불가','DELETE','/favorites/550',status=404,token=token_b)['code']=='FAVORITE404_1'
        request('두 번째 영화 등록','POST','/favorites',{'movieId':155},201,token=token_a)
        assert [row['movieId'] for row in request('최신 등록 순서','GET','/favorites',token=token_a)['result']]==[155,550]
        assert request('즐겨찾기 해제','DELETE','/favorites/550',token=token_a)['result'] is None
        assert request('해제 후 여부','GET','/favorites/550',token=token_a)['result']=={'isFavorite':False}
        assert request('없는 즐겨찾기 해제','DELETE','/favorites/550',status=404,token=token_a)['code']=='FAVORITE404_1'
        request('영화 ID 0 거절','POST','/favorites',{'movieId':0},400,token=token_a)
        request('영화 ID 누락 거절','POST','/favorites',{},400,token=token_a)
        both={'movieId':238,'score':5,'comment':'평점과 즐겨찾기 함께 저장','addToFavorites':True}
        saved=request('영화 기록 동시 저장','POST','/movie-records',both,201,token=token_a)['result']
        assert saved['rating']['movieId']==238 and saved['favorite']['movieId']==238
        counts=(count('rating'),count('favorite'))
        assert request('영화 기록 중복','POST','/movie-records',both,409,token=token_a)['code']=='RATING409_1'
        assert counts==(count('rating'),count('favorite'))
        only=request('평점만 저장','POST','/movie-records',dict(both,movieId=239,addToFavorites=False),201,token=token_a)['result']
        assert only['rating']['movieId']==239 and only['favorite'] is None
        assert count('favorite')==counts[1]
        counts=(count('rating'),count('favorite'))
        assert request('기존 즐겨찾기 충돌','POST','/movie-records',dict(both,movieId=155),409,token=token_a)['code']=='FAVORITE409_1'
        assert counts==(count('rating'),count('favorite'))
        request('영화 기록 인증 필수','POST','/movie-records',both,401)
        request('즐겨찾기 선택 누락','POST','/movie-records',{'movieId':240,'score':5},400,token=token_a)
        request('잘못된 별점','POST','/movie-records',dict(both,movieId=240,score=6),400,token=token_a)
        # Only in this isolated temporary DB: fail the second INSERT after rating was saved.
        query("CREATE TRIGGER validation_favorite_failure BEFORE INSERT ON favorite FOR EACH ROW SIGNAL SQLSTATE '23000' SET MYSQL_ERRNO=1062, MESSAGE_TEXT='validation-only favorite insert failure';",'umc_movie')
        try:
            request('두 번째 저장 실패 시 전체 롤백','POST','/movie-records',dict(both,movieId=240),409,token=token_a)
            assert counts==(count('rating'),count('favorite')), 'Partial insert survived rollback'
        finally:
            query('DROP TRIGGER validation_favorite_failure;','umc_movie')
        request('롤백 후 정상 재시도','POST','/movie-records',dict(both,movieId=240),201,token=token_a)
        metadata={'passed':True,'http_cases':len(cases),'mysql_version':version,
            'favorite_apis':4,'movie_record_api':True,'member_isolation':True,
            'duplicate_not_inserted':True,'rating_only_supported':True,
            'rollback_after_second_insert_failure':True}
        (RESULTS/'http-results.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        (RESULTS/'verification.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print(f'PASS: {len(cases)} HTTP cases, favorite ownership and transaction rollback verified.',flush=True)
        if args.serve:
            stop=ROOT/'.validation-runtime/stop'
            stop.parent.mkdir(exist_ok=True)
            stop.unlink(missing_ok=True)
            print(f'API: http://localhost:{port}; create .validation-runtime/stop to stop.',flush=True)
            while not stop.exists():
                if app.poll() is not None or db.poll() is not None:
                    raise RuntimeError('An isolated server exited unexpectedly')
                time.sleep(1)
    finally:
        if app is not None and app.poll() is None:
            app.terminate()
            app.wait(timeout=20)
        if db.poll() is None:
            try:
                query('SHUTDOWN;')
                db.wait(timeout=20)
            except Exception:
                db.terminate()
                db.wait(timeout=20)
        app_log.close()
        db_log.close()
        print('Isolated Spring/MySQL processes stopped.', flush=True)


if __name__ == '__main__':
    main()
