"""시제품(PROTOTYPE): 의도 주장을 판 위에서 직접 둬 보고 성립하는지 확인해요.

노림: 상대가 쉬면 그 칸을 잡아서 이득을 보나요?
막기: 쉬면 상대가 그 칸을 잡아 이득을 보고, 최선의 수 뒤에는 그 이득이 사라지나요?
잡기: 지금 잡고 나서 되잡혀도 이득인가요?"""
import json, random, subprocess
from concurrent.futures import ThreadPoolExecutor
import evidence
from board import Board, VAL
from evidence import EXE, HERE
evidence.NODES = 250000


def forced(p, b, t):
    """차례인 쪽이 t를 잡게 했을 때의 점수예요. 잡을 수 없으면 None이에요."""
    if t not in b.p or b.color(t) == b.turn: return None
    ms = [s + t + ('q' if b.p[s] in 'Pp' and t[1] in '18' else '') for s in b.attackers(t, b.turn)]
    if not ms: return None
    p.stdin.write(f"ucinewgame\nsetoption name MultiPV value 1\nposition fen {b.fen()}\ngo nodes {evidence.NODES} searchmoves {' '.join(ms)}\n"); p.stdin.flush()
    v = None
    for l in p.stdout:
        if l.startswith('bestmove'): return v if '(none)' not in l and l.split()[1] in ms else None
        a = l.split()
        if ' score ' in l and ' pv ' in l:
            i = a.index('score'); x = int(a[i + 2]); v = x if a[i + 1] == 'cp' else (10000 - abs(x)) * (1 if x > 0 else -1)


def check(p, e, claim):
    kind, _, t = claim.partition(' '); b = Board(e['fen']); u = e['best']; B = b.push(u); V = e['after_best'][0]['cp']
    if kind == 'mate': return V > 9000
    if kind == 'quiet': return None
    if kind == 'gain':
        return b.captured(u) == t and VAL[b.p[t].lower()] - B.see(u[2:4], B.turn) > 0
    if kind == 'threat':
        if B.check(): return None
        v = forced(p, B.null(), t); return v is not None and v >= V + 80
    if b.check(): return None
    v = forced(p, b.null(), t)
    if v is None or -v > V - 150: return False
    w = forced(p, B, u[2:4] if u[:2] == t else t)
    return w is None or -w >= V - 50


def run(e):
    p = subprocess.Popen([EXE], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    b = Board(e['fen']); me = b.turn; ref = REF[str(e['id'])]; out = []
    wrong = {c for c in (V1[e['id']], V2[e['id']]) if c not in ref}
    # 무작위 주장: 판 위의 다른 기물을 타깃으로 한 그럴듯하지만 근거 없는 말이에요.
    pool = [('threat ' if b.color(s) != me else 'prevent ') + s for s, h in b.p.items() if h not in 'Kk']
    pool = sorted(c for c in pool if c.split()[1] not in {x.split()[-1] for x in ref} | {x.split()[-1] for x in wrong})
    for g, cs in (('기준 답', ref[:1]), ('규칙의 오답', sorted(wrong)), ('무작위', random.Random(e['id']).sample(pool, 5))):
        out += [(g, e['id'], c, check(p, e, c)) for c in cs]
    p.stdin.write('quit\n'); p.stdin.flush(); p.wait(); return out


if __name__ == '__main__':
    L = lambda f: json.loads((HERE / f).read_text(encoding='utf-8'))
    E, REF = L('evidence.json'), L('reference.json')
    V1 = {r['id']: (r['kind'] + ' ' + r['target']).strip() for r in L('result_v1.json')}
    V2 = {r['id']: (r['intents'][0]['kind'] + ' ' + r['intents'][0]['target']).strip() for r in L('result_v2.json')}
    with ThreadPoolExecutor(4) as x: O = [o for r in x.map(run, E) for o in r]
    for g in ('기준 답', '규칙의 오답', '무작위'):
        s = [o for o in O if o[0] == g]
        print(g, len(s), '통과', sum(o[3] is True for o in s), '걸러짐', sum(o[3] is False for o in s), '확인 불가', sum(o[3] is None for o in s))
        if g != '무작위': print('  걸러짐', [o[1:3] for o in s if o[3] is False], '\n  통과', [o[1:3] for o in s if o[3]])
        else: print('  통과', [o[1:3] for o in s if o[3]])
