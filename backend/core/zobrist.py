import random

random.seed(42)


def rand64():
    return random.getrandbits(64)


PIECES = (
    "wp", "wn", "wb", "wr", "wq", "wk",
    "bp", "bn", "bb", "br", "bq", "bk"
)

# Random key for every piece on every square.
ZOBRIST_PIECES = {
    piece: [
        [rand64() for _ in range(8)]
        for _ in range(8)
    ]
    for piece in PIECES
}


# Side to move.
ZOBRIST_TURN = rand64()

# Castling rights: WK, WQ, BK, BQ.
ZOBRIST_CASTLING = [rand64() for _ in range(4)]

# En passant file (a-h).
ZOBRIST_ENPASSANT = [rand64() for _ in range(8)]