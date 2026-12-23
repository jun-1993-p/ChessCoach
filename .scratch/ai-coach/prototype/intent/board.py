"""시제품(PROTOTYPE): 버릴 코드예요. 합법성은 엔진이 보장하고, 여기서는 판을 옮기고 공격 관계만 봐요."""
VAL = dict(p=1, n=3, b=3, r=5, q=9, k=100)
DIAG = [(1, 1), (1, -1), (-1, 1), (-1, -1)]
LINE = [(1, 0), (-1, 0), (0, 1), (0, -1)]
KNIGHT = [(1, 2), (2, 1), (-1, 2), (-2, 1), (1, -2), (2, -1), (-1, -2), (-2, -1)]


def sq(x, y): return 'abcdefgh'[x] + str(y + 1)
def xy(s): return ord(s[0]) - 97, int(s[1]) - 1


class Board:
    def __init__(self, fen):
        a = fen.split()
        self.p, self.turn, self.castle, self.ep = {}, a[1], a[2], a[3]
        for r, row in enumerate(a[0].split('/')):
            x = 0
            for h in row:
                if h.isdigit(): x += int(h)
                else: self.p[sq(x, 7 - r)] = h; x += 1

    def copy(self):
        b = object.__new__(Board)
        b.p, b.turn, b.castle, b.ep = dict(self.p), self.turn, self.castle, self.ep
        return b

    def color(self, s): return None if s not in self.p else 'w' if self.p[s].isupper() else 'b'

    def captured(self, u):
        if u[2:4] in self.p: return u[2:4]
        if self.p[u[:2]] in 'Pp' and u[0] != u[2]: return u[2] + u[1]
        return None

    def push(self, u):
        b = self.copy(); f, t = u[:2], u[2:4]
        c = self.captured(u)
        if c: del b.p[c]
        h = b.p.pop(f)
        b.p[t] = (u[4].upper() if h.isupper() else u[4]) if len(u) > 4 else h
        if h in 'Kk' and abs(ord(f[0]) - ord(t[0])) == 2:
            r = ('h' if t[0] == 'g' else 'a') + f[1]
            b.p[('f' if t[0] == 'g' else 'd') + f[1]] = b.p.pop(r)
        b.turn = 'b' if self.turn == 'w' else 'w'
        b.castle = ''.join(c for c in self.castle if not (
            (c in 'KQ' and h == 'K') or (c in 'kq' and h == 'k')
            or {'K': 'h1', 'Q': 'a1', 'k': 'h8', 'q': 'a8'}.get(c) in (f, t))) or '-'
        b.ep = '-'
        return b

    def null(self):
        b = self.copy(); b.turn = 'b' if self.turn == 'w' else 'w'; b.ep = '-'
        return b

    def fen(self):
        rows = []
        for y in range(7, -1, -1):
            r, n = '', 0
            for x in range(8):
                h = self.p.get(sq(x, y))
                if h: r += (str(n) if n else '') + h; n = 0
                else: n += 1
            rows.append(r + (str(n) if n else ''))
        return f"{'/'.join(rows)} {self.turn} {self.castle} {self.ep} 0 1"

    def attacks(self, s):
        h = self.p[s]; k = h.lower(); x, y = xy(s); out = []
        if k == 'p':
            d = 1 if h == 'P' else -1
            c = [(x - 1, y + d), (x + 1, y + d)]
        elif k == 'n': c = [(x + a, y + b) for a, b in KNIGHT]
        elif k == 'k': c = [(x + a, y + b) for a, b in DIAG + LINE]
        else:
            c = []
            for a, b in (DIAG if k == 'b' else LINE if k == 'r' else DIAG + LINE):
                i, j = x + a, y + b
                while 0 <= i < 8 and 0 <= j < 8:
                    c.append((i, j))
                    if sq(i, j) in self.p: break
                    i += a; j += b
        return [sq(i, j) for i, j in c if 0 <= i < 8 and 0 <= j < 8]

    def attackers(self, t, color):
        return [s for s in self.p if self.color(s) == color and t in self.attacks(s)]

    def king(self, c): return next(s for s, h in self.p.items() if h == ('K' if c == 'w' else 'k'))
    def check(self): return bool(self.attackers(self.king(self.turn), 'b' if self.turn == 'w' else 'w'))

    def see(self, t, color):
        """color가 t를 잡기 시작할 때 얻는 값이에요. 핀은 고려하지 않아요."""
        a = self.attackers(t, color)
        if not a or t not in self.p: return 0
        f = min(a, key=lambda s: VAL[self.p[s].lower()])
        v = VAL[self.p[t].lower()]
        b = self.copy(); b.p[t] = b.p.pop(f)
        return max(0, v - b.see(t, 'b' if color == 'w' else 'w'))

    def material(self, c):
        return sum((1 if self.color(s) == c else -1) * VAL[h.lower()] for s, h in self.p.items() if h not in 'Kk')


def text(b, line):
    """수순을 읽기 쉬운 긴 표기로 바꿔요."""
    out = []
    for u in line:
        h = b.p[u[:2]].upper()
        out.append(('' if h == 'P' else h) + u[:2] + ('x' if b.captured(u) else '-') + u[2:4] + (u[4:].upper() and '=' + u[4:].upper()))
        b = b.push(u)
        if b.check(): out[-1] += '+'
    return ' '.join(out)
