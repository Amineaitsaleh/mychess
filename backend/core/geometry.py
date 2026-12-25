"""Immutable paths for an 8x8 board. No mutable move objects are cached."""

ORTHOGONAL = ((1, 0), (-1, 0), (0, 1), (0, -1))
DIAGONAL = ((1, 1), (1, -1), (-1, 1), (-1, -1))
KNIGHT = ((2, -1), (2, 1), (1, -2), (1, 2),
          (-1, -2), (-1, 2), (-2, -1), (-2, 1))
SQUARES = tuple((r, c) for r in range(8) for c in range(8))


def targets(steps):
    return {(r, c): tuple((r + dr, c + dc) for dr, dc in steps
                          if 0 <= r + dr < 8 and 0 <= c + dc < 8)
            for r, c in SQUARES}


def rays(r, c, directions):
    paths = []
    for dr, dc in directions:
        if dr == dc == 0:
            raise ValueError("A ray needs a nonzero direction")
        path = []
        i, j = r + dr, c + dc
        while 0 <= i < 8 and 0 <= j < 8:
            path.append((i, j))
            i += dr
            j += dc
        if path:
            paths.append(tuple(path))
    return tuple(paths)


# Keep Atlas02's original move order for equally scored alternatives.
JUMPS = {'n': targets(KNIGHT), 'k': targets(ORTHOGONAL + DIAGONAL)}
LINES = {p: {sq: rays(*sq, steps) for sq in SQUARES}
         for p, steps in [('r', ORTHOGONAL), ('b', DIAGONAL)]}
LINES['q'] = {sq: LINES['r'][sq] + LINES['b'][sq] for sq in SQUARES}
PAWN_SOURCES = {'b': targets(((-1, -1), (-1, 1))),
                'w': targets(((1, -1), (1, 1)))}
