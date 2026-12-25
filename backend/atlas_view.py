"""Display metadata recorded only for real moves, never in the search tree."""
from datetime import datetime, timezone
from time import monotonic
from uuid import uuid4

from backend.evaluation.incremental_eval import evaluate


def square(s):
    return 'abcdefgh'[s['col']] + str(8 - s['row'])


def notation(g, m):
    kind = m['type']
    if kind in ('castleK', 'castleQ'):
        return 'O-O' if kind == 'castleK' else 'O-O-O'
    src, dst = m['from'], m['to']
    capture = kind == 'enpassant' or g.board[dst['row']][dst['col']] != '.'
    piece = g.board[src['row']][src['col']][1]
    suffix = '=' + m['piece'].upper() if kind == 'promotion' else ''
    if piece == 'p':
        prefix = square(src)[0] if capture else ''
    else:
        prefix = piece.upper()
        others = [a['from'] for a in g.get_all_moves(g.turn)
                  if a['piece'] == piece and a['to'] == dst and a['from'] != src]
        if others:
            if all(o['col'] != src['col'] for o in others):
                prefix += square(src)[0]
            elif all(o['row'] != src['row'] for o in others):
                prefix += square(src)[1]
            else:
                prefix += square(src)
    return prefix + ('x' if capture else '') + square(dst) + suffix


def frame(game, san='', taken=None):
    return dict(san=san, taken=taken, check=game.is_in_check(),
                score=evaluate(game, 'w'), clocks=game.atlas_clocks.copy(),
                board=[''.join(x if x != '.' else '..' for x in row) for row in game.board])


def init(game):
    if not hasattr(game, 'atlas_frames'):
        game.atlas_id = uuid4().hex
        game.atlas_date = datetime.now(timezone.utc).strftime('%Y.%m.%d')
        game.atlas_clocks = {'w': 0., 'b': 0.}
        game.atlas_frames = [frame(game)]
        game.atlas_since = monotonic()


def play(game, move, level=None):
    init(game)
    san = notation(game, move)
    side = game.turn
    undo = game.make_move(move)
    now = monotonic()
    game.atlas_clocks[side] += now - game.atlas_since
    game.atlas_since = now
    if game.status == 'checkmate':
        san += '#'
    elif game.is_in_check():
        san += '+'
    taken = game.turn + 'p' if move['type'] == 'enpassant' else undo['captured']
    item = frame(game, san, None if taken == '.' else taken)
    if level:
        item['level'] = level
    game.atlas_frames.append(item)


def snapshot(game):
    init(game)
    clocks = game.atlas_clocks.copy()
    if game.status == 'ongoing':
        clocks[game.turn] += monotonic() - game.atlas_since
    return dict(frames=game.atlas_frames, clocks=clocks, match=game.atlas_id, date=game.atlas_date)


def stale(game, token):
    if not token:
        return False
    init(game)
    return token != f"{game.atlas_id}/{len(game.moves_log)}"
