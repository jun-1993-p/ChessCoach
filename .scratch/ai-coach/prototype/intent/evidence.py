"""시제품(PROTOTYPE): 국면마다 엔진 근거를 뽑아 evidence.json에 저장해요. 점수는 모두 사용자 쪽에서 본 값이에요."""
import json, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from board import Board, text
HERE = Path(__file__).parent
EXE = str(HERE.parents[3] / 'tools/win/stockfish_13_win_x64_bmi2/stockfish_13_win_x64_bmi2.exe')
NODES = 1500000


def search(p, fen, k):
    p.stdin.write(f'ucinewgame\nsetoption name MultiPV value {k}\nposition fen {fen}\ngo nodes {NODES}\n'); p.stdin.flush()
    r = {}
    for l in p.stdout:
        if l.startswith('bestmove'): break
        m = re.match(r'info depth (\d+).* multipv (\d) score (cp|mate) (-?\d+) nodes.* pv (.*)', l)
        if m:
            v = int(m[4]); v = v if m[3] == 'cp' else (10000 - abs(v)) * (1 if v > 0 else -1)
            pv = m[5].split()[:9]; old = r.get(m[2])
            # 마지막 깊이의 수순이 잘렸으면 같은 첫 수의 앞 깊이 수순을 써요.
            if old and len(pv) < 4 and old['pv'][0] == pv[0]: pv = old['pv']
            r[m[2]] = dict(cp=v, pv=pv)
    return [r[k] for k in sorted(r)]


def run(c):
    p = subprocess.Popen([EXE], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    p.stdin.write('setoption name Hash value 64\n')
    b = Board(c['fen']); best = c['best'][0]['pv'][0]
    flip = lambda L: [dict(cp=-a['cp'], pv=a['pv']) for a in L]
    e = dict(id=c['id'], best=best, played=c['played'], fen=c['fen'])
    e['top'] = search(p, b.fen(), 3)
    # 지금 상대가 노리는 것: 내가 쉬면 상대가 무엇을 두나요?
    e['threat'] = [] if b.check() else flip(search(p, b.null().fen(), 2))
    nb, np = b.push(best), b.push(c['played'])
    e['after_best'] = flip(search(p, nb.fen(), 3))
    e['after_played'] = flip(search(p, np.fen(), 2))
    # 최선의 수가 새로 노리는 것: 상대가 쉬면 내가 무엇을 두나요?
    e['follow'] = [] if nb.check() else search(p, nb.null().fen(), 2)
    p.stdin.write('quit\n'); p.stdin.flush(); p.wait()
    return e


if __name__ == '__main__':
    C = json.loads((HERE.parents[1] / 'evaluation/candidates.json').read_text(encoding='utf-8'))
    with ThreadPoolExecutor(4) as x: E = list(x.map(run, C))
    (HERE / 'evidence.json').write_text(json.dumps(E, indent=1), encoding='utf-8')
    for e in E:
        b = Board(e['fen']); f = lambda B, L: ' || '.join(f"{a['cp']} {text(B, a['pv'][:7])}" for a in L) or '(체크)'
        print(f"#{e['id']} {e['fen'].rsplit(' ', 4)[0]}\n 후보 {f(b, e['top'])}\n 상대위협 {f(b.null(), e['threat'])}\n 최선뒤 {f(b.push(e['best']), e['after_best'][:2])}\n 최선이 노림 {f(b.push(e['best']).null(), e['follow'][:1])}\n 둔 수 {text(b, [e['played']])} {f(b.push(e['played']), e['after_played'][:1])}")
