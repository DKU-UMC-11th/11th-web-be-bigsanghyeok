"""Remove the duplicate guard temporarily, preserve failed reports, and always restore source."""
from pathlib import Path
import json
import shutil
import subprocess
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
source = ROOT / 'src/main/java/com/umc/movie/service/FavoriteService.java'
original = source.read_text(encoding='utf-8')
guard = '''        if (favoriteRepository.existsByMember_MemberIdAndMovieId(memberId, request.movieId())) {
            throw new ApiException(HttpStatus.CONFLICT, "FAVORITE409_1",
                    "이미 이 영화를 즐겨찾기하셨습니다.");
        }
'''
assert original.count(guard) == 1, 'Duplicate guard not found'
out = ROOT / 'results'
out.mkdir(exist_ok=True)
try:
    source.write_text(original.replace(guard, ''), encoding='utf-8')
    run = subprocess.run(['cmd.exe', '/d', '/c', 'gradlew.bat', '--no-daemon', 'test', '--tests', '*Favorite*'],
        cwd=ROOT, capture_output=True, timeout=180, creationflags=subprocess.CREATE_NO_WINDOW)
    (out / 'regression-failure.log').write_bytes(run.stdout + run.stderr)
    failures = []
    for path in (ROOT / 'build/test-results/test').glob('TEST-*.xml'):
        suite = ET.parse(path).getroot()
        failures.extend({'class':suite.attrib['name'], 'test':test.attrib['name'],
            'message':test.find('failure').attrib.get('message','')}
            for test in suite.findall('testcase') if test.find('failure') is not None)
    assert run.returncode != 0, 'Mutation should fail tests'
    assert any('FavoriteServiceTest' in f['class'] for f in failures), failures
    assert any('FavoriteApiTest' in f['class'] for f in failures), failures
    shutil.copytree(ROOT / 'build/reports/tests/test', out / 'regression-failure-report', dirs_exist_ok=True)
    (out / 'regression-failure.json').write_text(json.dumps({'expected_failure':True,'failures':failures},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('EXPECTED FAILURE: duplicate guard removal breaks unit and integration tests.', flush=True)
finally:
    source.write_text(original, encoding='utf-8')
    print('Original duplicate guard restored.', flush=True)
