"""Moteur MyChess pour le GameState corrigé du kit.

La table est locale à une décision du moteur. Elle est partagée par toutes
les itérations de cette décision. Aucun paquet supplémentaire n'est requis.
"""
from dataclasses import dataclass
from math import isfinite
from time import perf_counter

from backend.evaluation.incremental_eval import evaluate


EXACT = "EXACT"
LOWER = "LOWER"
UPPER = "UPPER"
MATE = 9999
Q_LIMIT = 8
DEFAULT_TT_SIZE = 65_536
HISTORY_LIMIT = 90
# Niveau -> (profondeur maximale, secondes par décision)
LEVELS = {"easy": (3, 0.5), "medium": (5, 2.0), "hard": (7, 5.0), "expert": (9, 10.0)}


class _TimeUp(Exception):
    """Interruption interne, remontée après les undo_move."""


MVV_RANK = {"p": 1, "n": 2, "b": 3, "r": 4, "q": 5, "k": 6}


def history_key(side, move):
    """Historique partagé par couleur, type de pièce et case d'arrivée."""
    dest = move["to"]
    return side, move["piece"], dest["row"], dest["col"]


def move_key(move):
    """Identité immuable, y compris le choix de la promotion."""
    if move is None:
        return None
    origin, dest = move["from"], move["to"]
    return (origin["row"], origin["col"], dest["row"], dest["col"],
            move["piece"], move["type"])


@dataclass(frozen=True, slots=True)
class TTEntry:
    key: tuple
    depth: int
    score: int
    flag: str
    best_move: tuple | None


class TranspositionTable:
    """Une entrée par case. Vérifier la clé entière après indexation."""
    def __init__(self, size=DEFAULT_TT_SIZE):
        if type(size) is not int or size < 1:
            raise ValueError("tt_size doit être un entier positif")
        self.size = size
        self.slots = {}  # allocation à la demande

    def __len__(self):
        return len(self.slots)

    def clear(self):
        self.slots.clear()

    def probe(self, key):
        entry = self.slots.get(key[0] % self.size)
        return entry if entry is not None and entry.key == key else None

    def store(self, key, depth, score, flag, best_move):
        index = key[0] % self.size
        old = self.slots.get(index)
        if old is not None:
            if old.depth > depth:
                return
            if old.depth == depth and old.flag == EXACT and flag != EXACT:
                return
        self.slots[index] = TTEntry(key, depth, score, flag, move_key(best_move))


class Engine:
    """Tri des captures et des coups calmes sans réduction de profondeur."""

    def __init__(self, game_state, color, *, use_tt=True,
                 tt_size=DEFAULT_TT_SIZE, verbose=True,
                 use_history=True, use_mvv_lva=True):
        self.game_state = game_state
        self.color = color
        self.use_tt = use_tt
        self.verbose = verbose
        self.use_history = use_history
        self.use_mvv_lva = use_mvv_lva
        self.tt = TranspositionTable(tt_size)
        self._reset()

    def _reset(self):
        self.tt.clear()
        self.pv_move = None
        self.killers = {}
        self.history = {}
        self.last_score = None
        self.nodes = self.qnodes = 0
        self.tt_probes = self.tt_hits = self.tt_returns = 0
        self.iterations = []
        self._deadline = None
        self.completed_depth = 0
        self.timed_out = False
        self.elapsed = 0.0

    def _tt_key(self, depth):
        """Le score peut dépendre du compteur des 75 coups et des répétitions.

        Avec les règles du kit, il faut cinq occurrences pour la nulle automatique.
        Une même position ne peut revenir en moins de 4 demi-coups. Si l'horizon
        restant est <= 12, une position vue une seule fois ne peut atteindre 5.
        Au-delà, conserver tous les comptes. Une quiétude peut encore jouer
        Q_LIMIT + 1 coups en cas d'échecs successifs.
        """
        g = self.game_state
        key = g.repetition_key() if g.enpassant else g.hash
        if g.halfmove_clock == 0:
            # Après une capture ou une poussée de pion, les positions antérieures
            # ne sont plus accessibles. La position courante vient d'apparaître.
            history = ()
        elif depth + Q_LIMIT + 1 <= 12:
            history = tuple((k, n) for k, n in g.position_counts.items() if n >= 2)
        else:
            history = tuple(g.position_counts.items())
        return key, g.halfmove_clock, history

    def get_level_move(self, level="hard"):
        depth, seconds = LEVELS[level]
        move = self.get_best_move_iterative(depth, time_limit=seconds)
        if self.verbose:
            print(f"Atlas02 {level} | Depth {self.completed_depth}/{depth} | "
                  f"{self.elapsed:.3f}s | Timeout {self.timed_out}", flush=True)
        return move

    def get_best_move_iterative(self, max_depth, *, time_limit=None):
        """Sans limite par défaut. Le délai porte sur la recherche seule."""
        if time_limit is not None and (not isfinite(time_limit) or time_limit < 0):
            raise ValueError("Durée invalide")
        self._reset()
        best_move = completed_score = None
        start = perf_counter()
        if time_limit is not None:
            self._deadline = start + time_limit
        try:
            for depth in range(1, max_depth + 1):
                before = perf_counter()
                if self._deadline is not None and before >= self._deadline:
                    raise _TimeUp
                move = self.get_best_move(depth)
                now = perf_counter()
                if move is None:
                    break
                if self._deadline is not None and now >= self._deadline:
                    raise _TimeUp
                best_move = move
                completed_score = self.last_score
                self.completed_depth = depth
                seconds = now - start
                self.iterations.append(dict(
                    depth=depth, score=self.last_score, seconds=seconds,
                    iteration_seconds=now - before, nodes=self.nodes, qnodes=self.qnodes,
                    tt_hits=self.tt_hits, tt_probes=self.tt_probes,
                    tt_returns=self.tt_returns, table_size=len(self.tt),
                ))
                if self.verbose:
                    print(f"Depth {depth} | Total {seconds:.3f}s | Nodes {self.nodes} "
                          f"| TT hits {self.tt_hits}/{self.tt_probes} "
                          f"| TT returns {self.tt_returns} | Entries {len(self.tt)}",
                          flush=True)
        except _TimeUp:
            self.timed_out = True
            self.last_score = completed_score
            self.pv_move = best_move
            if best_move is None:
                # Même avec un budget nul, retourner un coup légal si possible.
                g = self.game_state
                if g.status == "ongoing" and g.turn == self.color:
                    moves = self.order_moves(g.get_all_moves(g.turn), root=True)
                    best_move = moves[0] if moves else None
        finally:
            self._deadline = None
            self.elapsed = perf_counter() - start
        return best_move

    def get_best_move(self, depth):
        if depth < 1:
            raise ValueError("La profondeur racine doit être positive")
        g = self.game_state
        self.last_score = None
        if g.status != "ongoing" or g.turn != self.color:
            return None
        # Garder le départage d'origine à la racine en cas de scores égaux.
        moves = self.order_moves(g.get_all_moves(self.color), depth, root=True)
        if not moves:
            return None
        self.nodes += 1
        alpha, beta = -float("inf"), float("inf")
        best_move = moves[0]
        for move in moves:
            if self._deadline is not None and perf_counter() >= self._deadline:
                raise _TimeUp
            undo = g.make_move(move)
            try:
                score = -self.search(depth - 1, -beta, -alpha)
            finally:
                g.undo_move(undo)
            if score > alpha:
                alpha, best_move = score, move
        self.last_score = alpha
        self.pv_move = best_move
        return best_move

    def search(self, depth, alpha, beta):
        g = self.game_state
        self.nodes += 1
        # Les fins de partie sont prioritaires, même avec une entrée en cache.
        if g.status == "checkmate":
            return -MATE
        if g.status in ("stalemate", "drawn"):
            return 0

        alpha_start = alpha
        hint = None
        if self.use_tt:
            key = self._tt_key(depth)
            self.tt_probes += 1
            entry = self.tt.probe(key)
            if entry is not None:
                self.tt_hits += 1
                hint = entry.best_move
                # À horizon différent, seul le coup sert au tri. Ce choix
                # préserve la sémantique d'une comparaison à profondeur fixe.
                if entry.depth == depth and (
                    entry.flag == EXACT
                    or (entry.flag == LOWER and entry.score >= beta)
                    or (entry.flag == UPPER and entry.score <= alpha)
                ):
                    self.tt_returns += 1
                    return entry.score

        best_move = None
        if depth == 0:
            # Seule l'entrée de la quiétude est mémorisée. Ses appels
            # récursifs ont un budget différent et ne consultent pas la TT.
            best = self.quiescence(alpha, beta)
        else:
            best = -float("inf")
            moves = self.order_moves(g.get_all_moves(g.turn), depth, hint)
            if not moves:
                return -MATE if g.is_in_check(g.turn) else 0
            for move in moves:
                if self._deadline is not None and perf_counter() >= self._deadline:
                    raise _TimeUp
                undo = g.make_move(move)
                try:
                    score = -self.search(depth - 1, -beta, -alpha)
                finally:
                    g.undo_move(undo)
                if score > best:
                    best, best_move = score, move
                alpha = max(alpha, best)
                if alpha >= beta:
                    if self.use_history and move["type"] in ("normal", "double"):
                        hk = history_key(g.turn, move)
                        # Récompenser les coups calmes qui ont provoqué une coupure.
                        bonus = self.history.get(hk, 0) + depth * depth
                        self.history[hk] = min(HISTORY_LIMIT, bonus)
                    if move["type"] == "normal":
                        killers = self.killers.setdefault(depth, [])
                        if move not in killers:
                            killers.insert(0, move)
                            del killers[2:]
                    break

        if self.use_tt:
            if best <= alpha_start:
                flag = UPPER
            elif best >= beta:
                flag = LOWER
            else:
                flag = EXACT
            self.tt.store(key, depth, best, flag, best_move)
        return best

    def order_moves(self, moves, depth=None, tt_move=None, *, root=False):
        # Un coup de la table doit faire partie des coups légaux générés.
        scores = []
        killers = self.killers.get(depth, ())
        for move in moves:
            kind = move["type"]
            if kind == "promotion":
                candidates = [dict(move, piece=p) for p in ("q", "r", "b", "n")]
                base = 400
            else:
                candidates = (move,)
                if kind == "capture":
                    base = 300
                    if self.use_mvv_lva and not root:
                        # MVV-LVA : victime la plus chère, puis attaquant le moins cher.
                        dst = move["to"]
                        victim = self.game_state.board[dst["row"]][dst["col"]][1]
                        base += 8 * MVV_RANK[victim] - MVV_RANK[move["piece"]]
                elif kind in ("castleK", "castleQ", "enpassant"):
                    base = 250
                elif self.use_history and depth is not None and not root:
                    bonus = self.history.get(history_key(self.game_state.turn, move), 0)
                    base = bonus + (1 if kind == "double" else 0)
                else:
                    base = 100 if kind == "double" else 0
            for candidate in candidates:
                score = base
                if candidate in killers:
                    score = 200
                if candidate == self.pv_move:
                    score += 1000
                if tt_move is not None and move_key(candidate) == tt_move:
                    score += 2000
                scores.append((score, candidate))
        scores.sort(key=lambda item: item[0], reverse=True)
        return [move for _, move in scores]

    def quiescence(self, alpha, beta, depth=0):
        self.qnodes += 1
        if depth:
            self.nodes += 1  # La première visite est déjà comptée par search().
        g = self.game_state
        if g.status == "checkmate":
            return -MATE
        if g.status in ("stalemate", "drawn"):
            return 0

        in_check = g.is_in_check(g.turn)
        if not in_check:
            stand_pat = self.evaluation(g.turn)
            if stand_pat >= beta:
                return beta
            if depth >= 3:
                return stand_pat
            alpha = max(alpha, stand_pat)

        moves = g.get_all_moves(g.turn, tactical=not in_check)
        for move in self.order_moves(moves):
            if self._deadline is not None and perf_counter() >= self._deadline:
                raise _TimeUp
            undo = g.make_move(move)
            try:
                if depth < Q_LIMIT:
                    score = -self.quiescence(-beta, -alpha, depth + 1)
                elif g.status == "checkmate":
                    score = MATE
                elif g.status in ("stalemate", "drawn"):
                    score = 0
                else:
                    score = -self.evaluation(g.turn)
            finally:
                g.undo_move(undo)
            if score >= beta:
                return beta
            alpha = max(alpha, score)
        return alpha

    def evaluation(self, color):
        return evaluate(self.game_state, color)
