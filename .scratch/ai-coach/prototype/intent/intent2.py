"""시제품(PROTOTYPE): 두 번째 규칙이에요. 1차의 오답을 본 뒤 고쳤으니, 여기의 점수는 실제 정확도보다 높게 나와요.

후보를 모두 만든 다음 순위를 매겨요. 후보에 정답이 있는지와 첫째 후보가 정답인지를 따로 세요."""
import json
from board import Board, VAL, text
from intent import HERE, tags


def first_captures(b, line, n=5):
    """차례인 쪽이 수순에서 잡는 칸을 순서대로 돌려줘요. 이득이 남는 잡기만 봐요."""
    me = b.turn; out = []; c = b
    for i, u in enumerate(line[:n]):
        s = c.captured(u)
        if c.turn == me and s:
            nxt = c.push(u); lost = nxt.see(u[2:4], nxt.turn)
            if VAL[c.p[s].lower()] - lost > 0 or i == 0: out.append((s, VAL[c.p[s].lower()] - lost, i))
        c = c.push(u)
    return out


def candidates(e):
    b = Board(e['fen']); u = e['best']; B = b.push(u); me = b.turn; op = B.turn; V = e['after_best'][0]['cp']; C = []
    if V > 9000: C.append((9999, 'mate', '', '최선의 수순이 메이트로 끝나요'))
    s = b.captured(u)
    if s:
        net = VAL[b.p[s].lower()] - B.see(u[2:4], op)
        if net > 0: C.append((300 + 100 * net, 'gain', s, '잡고 나서 되잡혀도 이득이에요'))
    # 막기: 상대의 위협이 이득 있는 잡기로 시작하고, 최선의 수 뒤에는 그 이득이 사라져야 해요.
    for a in e['threat'][:1]:
        N = b.null()
        for t, g, i in first_captures(N, a['pv'], 3):
            if i or g <= 0 or V - a['cp'] < 150: continue
            moved = u[2:4] if u[:2] == t else t
            left = B.see(moved, op) if moved in B.p and B.color(moved) == me else 0
            refuted = e['after_played'][0]['pv'][0][2:4] == t
            if left < g or a['pv'][0] != e['after_best'][0]['pv'][0]: C.append((min(V - a['cp'], 900) * (1 if refuted else .55), 'prevent', t, '가만히 있으면 상대가 이 기물을 잡아요'))
    # 노림: 상대가 쉬면 이득 있는 잡기가 있어요. 새로 생긴 위협만 세요.
    if e['follow']:
        f = e['follow'][0]; caps = first_captures(B.null(), f['pv'])
        if f['cp'] > 9000: C.append((1000, 'threat', f['pv'][0][2:4], '상대가 쉬면 메이트예요'))
        elif caps and f['cp'] - V >= 80 or caps and V - e['top'][1]['cp'] >= 300 and caps[0][1] >= 3:
            t, g, i = caps[0]
            gain = max(f['cp'] - V, V - e['top'][1]['cp'])
            if g > 0: C.append((min(gain, 900) * (1 if i == 0 else .7), 'threat', t, '상대가 쉬면 이 기물을 잡아요'))
    if not C: C.append((0, 'quiet', u[2:4], '뚜렷한 위협이 없어요'))
    return sorted(C, reverse=True)


if __name__ == '__main__':
    E = json.loads((HERE / 'evidence.json').read_text(encoding='utf-8')); ref = json.loads((HERE / 'reference.json').read_text(encoding='utf-8'))
    n1 = n2 = 0; R = []
    for e in E:
        C = candidates(e); a = ref[str(e['id'])]; g = [(k + ' ' + t).strip() for _, k, t, _ in C]
        ok, rec = g[0] in a, any(x in a for x in g); n1 += ok; n2 += rec; b = Board(e['fen'])
        print('O' if ok else '순위' if rec else 'X', e['id'], text(b, [e['best']]), [(x, round(c[0])) for x, c in zip(g, C)], '기준', a)
        R.append(dict(id=e['id'], ok=ok, candidate_ok=rec, intents=[dict(kind=k, target=t, why=w, score=round(p), tags=tags(b, b.push(e['best']), e['best'], k, t)) for p, k, t, w in C], ref=a))
    print('첫째 후보', n1, '후보 안', n2, '/', len(E))
    (HERE / 'result_v2.json').write_text(json.dumps(R, ensure_ascii=False, indent=1), encoding='utf-8')
