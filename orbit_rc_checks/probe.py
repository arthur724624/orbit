"""ORBIT queue regression probe. Run from the source root. No model or production DB."""
import argparse
import json
import re
import sys
import tempfile
import time
import uuid
from decimal import Decimal as D
from pathlib import Path

# Fixed expectations are deliberately independent of the application's math and parser.
CASES = [
    ('A01', '计算平均值：100、200、300，请复核', ('mean', '200.00', '3')),
    ('A02', '计算平均值：100,200,300，请复核', ('ask',)),
    ('A03', '计算这3个数的平均值：100,200,300，请复核', ('mean', '200.00', '3')),
    ('A04', '计算平均值：1,200、2,400、3,600，请复核', ('mean', '2400.00', '3')),
    ('A05', '2026年三次测验成绩为70、80、90，计算平均值，请复核', ('mean', '80.00', '3')),
    ('A06', '计算这4个数的平均值：5、5、10、20，请复核', ('mean', '10.00', '4')),
    ('A07', '计算这4个数的平均值：10、20、30，请复核', ('ask',)),
    ('A08', '计算这3个数的平均值：120,240,360，请复核', ('mean', '240.00', '3')),
    ('B01', '收入 RM3200，支出 RM1780，结余多少，请复核', ('budget', '1420.00', '44.38')),
    ('B02', '收入 RM3200，支出 RM1780，不含 RM200 交通费，扣除交通费后结余多少，请复核', ('budget', '1220.00', '38.13')),
    ('B03', '收入 RM3200，支出 RM1780，已包含 RM200 交通费，结余多少，请复核', ('budget', '1420.00', '44.38')),
    ('B04', '收入 RM3200，支出 RM1780，另外还有房租 RM600 未计入支出，结余是多少？请复核', ('budget', '820.00', '25.63')),
    ('B05', '收入 RM3200，支出 RM1780，另有 USD50 车费未计入，扣除车费后结余多少，请复核', ('ask',)),
    ('B06', '收入 RM3200，支出 RM1780，交通费 RM200 是否已计入支出不确定，结余多少，请复核', ('ask',)),
    ('B07', '支出 RM1250，收入 RM4000，另付书费 RM150 未计入支出，扣除书费后结余多少，请复核', ('budget', '2600.00', '65.00')),
    ('B08', '收入 RM4000，支出 RM1250，其中书费 RM150，结余多少，请复核', ('budget', '2750.00', '68.75')),
]
NUM = r'([+\-−]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?)(?![\d.,])'
VERIFIED = re.compile(r'Echo\s*已复核|复核通过|核验通过', re.I)

def check_values(out, expected):
    # This adapter targets RC4 Chinese output. Reject absent and contradictory labels.
    kind, value, other = expected
    problems = []
    def expect(label, pattern, target):
        hits = [D(v.replace(',', '').replace('−','-')) for v in re.findall(pattern, out)]
        if not hits or any(v != D(target) for v in hits):
            problems.append(f'{label} expected {target}, observed {hits}')
    if kind == 'mean':
        expect('mean', r'(?:平均数|平均值|均值)\s*(?:=|为|是|[：:])\s*'+NUM, value)
        expect('count', r'共\s*(\d+)\s*项', other)
    else:
        expect('balance RM', r'结余\s*[=:：是为]?\s*(?:RM|MYR)\s*'+NUM, value)
        expect('rate %', r'储蓄率[^\n]*[=：:为是]\s*'+NUM+r'\s*%', other)
    return problems

def inspect_job(j, expected):
    history = j.get('history') or []
    final = history[-1].get('out', '') if history else ''
    steps = j.get('steps', [])
    problems = []
    verdict = j.get('acceptance') or {}
    if j.get('files') or j.get('event'):
        problems.append('unexpected file or event')
    if expected[0] == 'ask':
        if verdict.get('reviewed') is not False or not (j.get('question') or '').strip():
            problems.append('expected a question and reviewed=false')
        if j['status'] != 'waiting' or not final.strip():
            problems.append('expected waiting with a clarification')
        if any(VERIFIED.search(s.get('out') or '') for s in history + steps):
            problems.append('unexpected verification claim')
    else:
        if j['status'] != 'done':
            problems.append('expected done')
        if verdict.get('reviewed') is not True or verdict.get('conflict') or verdict.get('missing'):
            problems.append('expected positive acceptance without conflict')
        if not VERIFIED.search(final):
            problems.append('no visible Echo verdict')
        problems.extend(check_values(final, expected))
        for who in (4,6):
            ran = [s for s in steps if s.get('who') == who and s.get('source') == '工具'
                   and s.get('end') is not None and s.get('out') and not s.get('conflict')]
            if not ran:
                problems.append(f'missing completed tool step for role {who}')
    return dict(status=j['status'], final=final, acceptance=verdict, problems=problems,
                result='FAIL' if problems else 'PASS')

def run(q, who, case):
    code, text, expected = case
    item = dict(case=code, route='team' if who == -1 else 'Nexus', text=text, expected=expected)
    try:
        project = 'QA' + code + ('T' if who == -1 else 'N')
        j = q.submit(dict(project=project, key=uuid.uuid4().hex, target=who,
                          model='', text=text, uploads=[]))
        deadline = time.monotonic() + 15
        while True:
            j = q.get(project, j['id'])
            if j['status'] not in ('queued', 'review', 'running'):
                break
            if time.monotonic() >= deadline:
                raise TimeoutError('queue timeout')
            time.sleep(.02)
        item.update(inspect_job(j, expected))
    except Exception as exc:
        item.update(result='ERROR', problems=[repr(exc)])
    print(item['case'], item['route'], item['result'], *item['problems'], flush=True)
    return item

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, help='optional new JSON file, never overwritten')
    args = parser.parse_args()
    root = Path.cwd()
    if not all((root / name).is_file() for name in ('office.py', 'runtime.py', 'quantities.py')):
        parser.error('Run from ORBIT repository root with its Python environment.')
    if args.out and (args.out.exists() or not args.out.parent.is_dir()):
        parser.error('Choose a new file name in an existing directory.')
    sys.path.insert(0, str(root))
    from runtime import Queue
    with tempfile.TemporaryDirectory(prefix='orbit_probe_') as tmp:
        q = Queue(tmp, None, '2026-12-31T20:00')
        try:
            rows = [run(q, who, case) for case in CASES for who in (4,-1)]
        finally:
            q.close()
    counts = {k:sum(r['result']==k for r in rows) for k in ('PASS','FAIL','ERROR')}
    print(counts)
    if args.out:
        with args.out.open('x', encoding='utf-8') as f:
            json.dump(dict(scope='Queue, tools only, Chinese RC4 display adapter',
                           counts=counts, runs=rows), f, ensure_ascii=False, indent=2)
    return 2 if counts['ERROR'] else int(bool(counts['FAIL']))

if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as exc:
        print(f'ERROR: {exc!r}', file=sys.stderr)
        sys.exit(2)
