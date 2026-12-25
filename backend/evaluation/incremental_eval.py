"""Same material and piece-square scores as Atlas02, maintained per move."""

from backend.evaluation.evaluation_utils import get_pst_value, piece_value


MATERIAL = {kind: piece_value(kind) for kind in 'pnbrqk'}
# Leave both kings out of this table. Their squares are already tracked by
# GameState, and both king values can change at once at the endgame threshold.
VALUE = {
    color + kind: tuple(
        tuple(sign * (MATERIAL[kind] + get_pst_value(color + kind, r, c, False))
              if kind != 'k' else 0 for c in range(8))
        for r in range(8))
    for color, sign in (('w', 1), ('b', -1)) for kind in MATERIAL
}


def rebuild(game):
    """Initialize totals, also used for positions loaded directly from FEN."""
    score = total = 0
    for color, pieces in game.pieces_pos.items():
        for kind, squares in pieces.items():
            table = VALUE[color + kind]
            total += MATERIAL[kind] * len(squares)
            for r, c in squares:
                score += table[r][c]
    return game.hash, score, total


def current(game):
    # Some loaders replace board and pieces_pos on an existing GameState.
    cache = game._eval_cache
    return cache if cache[0] == game.hash else rebuild(game)


def evaluate(game, color):
    _, score, total = current(game)
    endgame = total < 1400
    wr, wc = game.white_king
    br, bc = game.black_king
    score += get_pst_value('wk', wr, wc, endgame)
    score -= get_pst_value('bk', br, bc, endgame)
    return score if color == 'w' else -score
