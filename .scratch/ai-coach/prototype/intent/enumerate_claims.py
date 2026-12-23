"""시제품(PROTOTYPE): 판 위의 모든 기물에 주장을 만들어 둬 보고, 통과한 것만 후보로 남겨요."""
import json, subprocess
from concurrent.futures import ThreadPoolExecutor
from board import Board
from evidence import EXE, HERE
from playout import check


def run(e):
    p = subprocess.Popen([EXE], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    b = Board(e['fen']); me = b.turn; s = b.captured(e['best'])
    cs = ['mate'] + (['gain ' + s] if s else []) + [('threat ' if b.color(x) != me else 'prevent ') + x for x, h in b.p.items() if h not in 'Kk' and x != s]
    out = [c for c in cs if check(p, e, c)]
    p.stdin.write('quit\n'); p.stdin.flush(); p.wait(); return e['id'], out


if __name__ == '__main__':
    L = lambda f: json.loads((HERE / f).read_text(encoding='utf-8'))
    E, REF = L('evidence.json'), L('reference.json')
    with ThreadPoolExecutor(4) as x: R = dict(x.map(run, E))
    hit = [i for i, c in R.items() if set(c) & set(REF[str(i)])]
    for i, c in R.items(): print('O' if i in hit else 'X', i, c, '기준', REF[str(i)])
    print('후보 안에 정답', len(hit), '/', len(R), '후보 수 평균', sum(map(len, R.values())) / len(R), '최대', max(map(len, R.values())), '후보 없음', [i for i, c in R.items() if not c])
