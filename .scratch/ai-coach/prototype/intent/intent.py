"""시제품(PROTOTYPE): 엔진 근거에 규칙을 적용해 주된 의도를 골라요. 합격 여부는 미리 적은 reference.json과 비교해요."""
import json
from pathlib import Path
from board import Board, VAL, text
HERE = Path(__file__).parent
BIG = 150   # 이만큼(센티폰) 달라져야 위협으로 봐요.


def target(b, line):
    """수순에서 처음 잡히는 칸을 타깃으로 봐요. 없으면 첫 수의 도착 칸이에요."""
    me = b.turn; c = b
    for u in line[:5]:
        if c.turn == me and c.captured(u): return c.captured(u)
        c = c.push(u)
    return line[0][2:4]


def tags(b, B, u, kind, t):
    out = []; me = b.turn; op = B.turn; to = u[2:4]
    if kind == 'mate': return ['메이트 위협']
    if t in b.p and b.color(t) == (me if kind == 'prevent' else op):
        if not b.attackers(t, me if kind == 'prevent' else op): out.append('매달린 기물')
    hit = [s for s in B.attacks(to) if B.color(s) == op and (B.p[s] in 'Kk' or VAL[B.p[s].lower()] > VAL[B.p[to].lower()] or not B.attackers(s, op))]
    if len(hit) >= 2: out.append('포크')
    for s in b.p:                                   # 비켜서 열린 줄의 공격이에요.
        if b.color(s) == me and s in B.p and s != u[:2] and b.p[s].lower() in 'brq':
            if any(B.color(x) == op and (x not in b.attacks(s)) and VAL[B.p[x].lower()] >= 3 for x in B.attacks(s)): out.append('디스커버드 어택'); break
    return out


def judge(e):
    b = Board(e['fen']); u = e['best']; B = b.push(u); me = b.turn
    V = e['after_best'][0]['cp']; r = dict(id=e['id'], V=V, played=e['after_played'][0]['cp'])
    fol = e['follow'][0] if e['follow'] else None; thr = e['threat'][0] if e['threat'] else None
    r['noact'] = V - thr['cp'] if thr else None      # 가만히 있으면 잃는 값
    r['push'] = fol['cp'] - V if fol else None        # 상대가 쉬면 얻는 값
    # 상대의 여러 응수에서도 남는 기물 이득 가운데 가장 작은 값이에요.
    gains = []
    for a in e['after_best']:
        c = B
        for x in a['pv'][:6]: c = c.push(x)
        gains.append(c.material(me) - b.material(me))
    r['material'] = min(gains)
    ref = e['after_played'][0]['pv']; P = b.push(e['played'])
    r['missed'] = text(P, ref[:3]); r['missed_target'] = target(P, ref)
    same = bool(thr) and any(ref[0] == a['pv'][0] for a in e['threat'])
    if V > 9000: k, t = 'mate', ''
    elif b.captured(u) and r['material'] >= 1: k, t = 'gain', b.captured(u)
    elif thr and same and r['noact'] >= BIG: k, t = 'prevent', target(b.null(), ref)
    elif fol and r['push'] >= BIG: k, t = 'threat', target(B.null(), fol['pv'])
    elif thr and r['noact'] >= BIG: k, t = 'prevent', target(b.null(), thr['pv'])
    else: k, t = 'quiet', u[2:4]
    r.update(kind=k, target=t, tags=tags(b, B, u, k, t), move=text(b, [u]), line=text(B, e['after_best'][0]['pv'][:4]))
    return r


if __name__ == '__main__':
    E = json.loads((HERE / 'evidence.json').read_text(encoding='utf-8'))
    ref = json.loads((HERE / 'reference.json').read_text(encoding='utf-8'))
    R = [judge(e) for e in E]; n = dict(full=0, kind=0)
    for r in R:
        a = ref[str(r['id'])]; got = (r['kind'] + ' ' + r['target']).strip()
        r['ref'] = a; r['ok'] = got in a; r['kind_ok'] = r['kind'] in [x.split()[0] for x in a]
        r['strict'] = got == a[0]
        n['full'] += r['ok']; n['kind'] += r['kind_ok']; n['strict'] = n.get('strict', 0) + r['strict']
        print('O' if r['ok'] else '종류만' if r['kind_ok'] else 'X', r['id'], r['move'], '|', got, r['tags'], '| 기준', a, '| 쉬면 손해', r['noact'], '노림', r['push'], '기물', r['material'], '| 놓침', r['missed'])
    print(n, len(R))
    (HERE / 'result.json').write_text(json.dumps(R, ensure_ascii=False, indent=1), encoding='utf-8')
