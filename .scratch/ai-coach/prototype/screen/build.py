"""시제품(PROTOTYPE): 3번 대국과 직접 쓴 설명으로 screen.html을 만들어요."""
import json, math, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE = Path(__file__).parent; sys.path.insert(0, str(HERE.parent / 'intent'))
import evidence
from board import Board
evidence.NODES = 250000
START = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1'
KO = dict(P='폰', N='나이트', B='비숍', R='룩', Q='퀸', K='킹')


def find(b, san):
    s = san.rstrip('+#')
    if s.startswith('O-O'): r = '1' if b.turn == 'w' else '8'; return 'e' + r + ('g' if s == 'O-O' else 'c') + r
    k = s[0] if s[0] in 'NBRQK' else 'P'; body = s.replace('x', '')[(k != 'P'):]; t, h = body[-2:], body[:-2]
    if k == 'P' and 'x' not in s:
        d = -1 if b.turn == 'w' else 1; f = t[0] + str(int(t[1]) + d)
        return (f if f in b.p else t[0] + str(int(t[1]) + 2 * d)) + t
    c = [q for q in b.attackers(t, b.turn) if b.p[q].upper() == k and all(x in q for x in h)]
    c = [q for q in c if (lambda n: not n.attackers(n.king(b.turn), n.turn))(b.push(q + t))]
    assert len(c) == 1, (san, c); return c[0] + t


def ev(f):
    p = subprocess.Popen([evidence.EXE], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    r = evidence.search(p, f, 1)[0]['cp']; p.stdin.write('quit\n'); p.stdin.flush(); p.wait()
    r = r if f.split()[1] == 'w' else -r
    return round(100 / (1 + math.exp(-0.00368208 * max(-1000, min(1000, r)))))


def line(b, sans):
    out = []
    for x in sans.split():
        u = find(b, x); b = b.push(u); out.append(dict(san=x, uci=u, fen=b.fen()))
    return out


L = next(l for l in open(HERE.parents[1] / 'evaluation/games.txt', encoding='utf-8') if l.startswith('3|')).strip().split('|')[4].split()
b = Board(START); G = []; F = []
for i, x in enumerate(L):
    u = find(b, x); F.append(b); b = b.push(u); G.append(dict(fen=b.fen(), uci=u, label=f"{i // 2 + 1}{'.' if i % 2 == 0 else '...'} {x}"))
with ThreadPoolExecutor(4) as x: W = list(x.map(ev, [g['fen'] for g in G]))
for g, w in zip(G, W): g['w'] = w
R, U, Y = '#b0352a', '#1f5fbf', '#e2b93d'
T = [dict(ply=11, playedKo='폰 d4', bestKo='비숍으로 c6 나이트 잡기', mine='d4 Nxe5 Nxe5 Bxb5', good='Bxc6 Bxc6 d4 cxd4 Nxd4',
          sum='c6 나이트를 먼저 잡아서 e5 폰을 지키는 수예요.', intents=['중앙에 폰을 세우기', 'c5 폰 공격하기'],
          think={'중앙에 폰을 세우기': '중앙을 넓히려는 생각은 자연스러워요. 하지만 e5 폰이 먼저 공격받고 있었고, c6 나이트가 비키면 b5 비숍도 위험했어요.', 'c5 폰 공격하기': 'd4가 c5 폰을 공격하는 것은 맞아요. 하지만 상대의 공격이 더 빨랐어요.'},
          first='내 기물 중 지켜지지 않은 것부터 봐요. 여기서는 b5 비숍을 지키는 기물이 없었어요.', signal='상대 기물 하나가 비키면 뒤의 기물이 내 기물을 공격하나요? 여기서는 c6 나이트 뒤에 d7 비숍이 있었어요.',
          say=dict(missed=dict(t='c6 나이트가 e5 폰을 잡으며 비키면 d7 비숍이 b5 비숍을 공격해요. 나이트를 되잡아도 b5 비숍을 잃어서 폰 하나를 손해 봐요.', ar=[['c6e5', R], ['d7b5', R]], sq=[['e5', Y], ['b5', Y]]),
                   does=dict(t='e5 폰을 공격하던 c6 나이트가 사라져요. d7 비숍에게 공격받을 수 있던 내 비숍도 나이트와 교환돼요.', ar=[['b5c6', U]], sq=[['c6', Y], ['e5', '#7db3e8']]))),
     dict(ply=21, playedKo='폰 b3', bestKo='나이트 a3', mine='b3 Nxc2 Bb2 Nxa1', good='Na3 Nxc2 Nxc2',
          sum='나이트 a3은 c2 비숍을 지키는 수예요.', intents=['b2 폰 지키기', 'c1 비숍의 길 열기'],
          think={'b2 폰 지키기': 'b2 폰이 공격받는 것은 맞게 봤어요. 하지만 더 급한 위협이 있었어요.', 'c1 비숍의 길 열기': '비숍을 꺼내려는 생각은 좋아요. 하지만 c2 비숍이 먼저 공격받고 있었어요.'},
          first='상대 기물 둘이 함께 노리는 칸부터 봐요. 여기서는 c2였어요.', signal='같은 칸을 상대 기물 둘이 노리면 지키는 수를 세어 봐요. 여기서는 나이트와 룩이 c2를 노렸어요.',
          say=dict(missed=dict(t='흑의 b4 나이트와 c8 룩이 함께 c2 비숍을 노려요. 나이트가 c2를 잡을 때 퀸으로 되잡으면 룩에게 퀸을 잃어요. 되잡지 않으면 a1 룩도 위험해요.', ar=[['b4c2', R], ['c8c2', R]], sq=[['c2', Y], ['a1', Y]]),
                   does=dict(t='a3 나이트가 c2를 함께 지켜요. 이제 나이트로 되잡을 수 있어서 거의 비슷한 형세예요.', ar=[['b1a3', U], ['a3c2', U]], sq=[['c2', '#7db3e8']])))]
for i, t in enumerate(T):
    q = F[t['ply'] - 1]; t.update(no=t['ply'] // 2 + 1, fen=q.fen(), wa=G[t['ply'] - 1]['w']); G[t['ply'] - 1]['key'] = i
    t['mine'], t['good'] = line(q, t['mine']), line(q, t['good']); t['played'], t['best'] = t['mine'][0]['uci'], t['good'][0]['uci']; t['wb'] = ev(t['good'][0]['fen'])
    print(t['no'], t['played'], t['best'], t['wb'], t['wa'])
(HERE / 'screen.html').write_text((HERE / 'template.html').read_text(encoding='utf-8').replace('/*DATA*/', json.dumps(dict(g=G, m=T), ensure_ascii=False)), encoding='utf-8')
