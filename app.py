"""Local, single-process demo. Each browser session owns one game."""
import copy
import time
import secrets
from collections import OrderedDict
from threading import RLock

from flask import Flask, jsonify, render_template, request, session

from backend.engine.engine import Engine, LEVELS
from backend.core.game import GameState
from backend import atlas_view

app = Flask(__name__)
app.secret_key = secrets.token_hex(32)
app.config.update(MAX_CONTENT_LENGTH=16384, SESSION_COOKIE_SAMESITE="Lax")

# Ephemeral storage for a local demo, capped at 128 recently used sessions.
games = OrderedDict()
lock = RLock()


def current_game():
    """Call with lock held. The ID is held in a signed Flask session cookie."""
    key = session.get("game_id")
    if key not in games:
        key = secrets.token_urlsafe(24)
        session["game_id"] = key
        games[key] = GameState()
        if len(games) > 128:
            games.popitem(last=False)
    games.move_to_end(key)
    return games[key]


def valid_square(sq):
    return isinstance(sq, dict) and all(
        type(sq.get(k)) is int and 0 <= sq[k] < 8 for k in ("row", "col")
    )


def state(game, move=None):
    result = None
    if game.status != "ongoing":
        winner = "Draw"
        reason = game.status
        if reason == "checkmate":
            winner = "white" if game.turn == "b" else "black"
        elif reason == "drawn":
            reason = game.draw_reason() or "draw"
        result = {"winner": winner, "victoryType": reason}
    return jsonify(**atlas_view.snapshot(game), board=game.board, turn=game.turn, check=game.is_in_check(),
                   history=game.moves_log, move=move, status=game.status,
                   gameOver=result, revision=len(game.moves_log))


@app.get("/")
def home():
    with lock:
        current_game()
    return render_template("atlas.html")


@app.get("/api/board")
def board():
    with lock:
        return state(current_game())


@app.post("/api/get_moves")
def get_moves():
    data = request.get_json(silent=True)
    square = data.get("square") if isinstance(data, dict) else None
    if not valid_square(square):
        return jsonify(error="Invalid square"), 400
    with lock:
        game = current_game()
        if game.status != "ongoing" or game.turn != "w":
            return jsonify(moves=[])
        return jsonify(moves=game.get_moves(square, game.turn))


@app.post("/api/move")
def move():
    data = request.get_json(silent=True)
    requested = data.get("move") if isinstance(data, dict) else None
    if not isinstance(requested, dict) or not all(
        valid_square(requested.get(k)) for k in ("from", "to")
    ):
        return jsonify(error="Invalid move"), 400

    with lock:
        if atlas_view.stale(current_game(), request.headers.get("X-Atlas-State")):
            return jsonify(error="Position changed"), 409
        game = current_game()
        if game.status != "ongoing" or game.turn != "w":
            return jsonify(error="Turn closed"), 409
        # Use only the canonical coordinates and piece from the server.
        source = {k: requested["from"][k] for k in ("row", "col")}
        for candidate in game.get_moves(source, game.turn):
            if candidate["to"] != requested["to"]:
                continue
            if candidate["type"] == "promotion":
                chosen = requested.get("piece")
                if chosen not in ("q", "r", "b", "n"):
                    return jsonify(error="Invalid promotion"), 400
                candidate = dict(candidate, piece=chosen)
            if (candidate["piece"] == requested.get("piece")
                    and candidate["type"] == requested.get("type")):
                atlas_view.play(game, candidate)
                return state(game, candidate)
        return jsonify(error="Illegal move"), 422


@app.post("/api/engine_move")
def engine_move():
    if request.args.get("level", "hard") not in LEVELS:
        return jsonify(error="Invalid engine level"), 400
    with lock:
        if atlas_view.stale(current_game(), request.headers.get("X-Atlas-State")):
            return jsonify(error="Position changed"), 409
        game = current_game()
        if game.status != "ongoing" or game.turn != "b":
            return jsonify(error="Turn closed"), 409

        key, revision = session["game_id"], len(game.moves_log)
        # The engine needs the moves, but not the display snapshots.
        frames = getattr(game, "atlas_frames", [])
        position = copy.deepcopy(game, {id(frames): []})

    # Start timer
    depth = 4
    print(f"Engine thinking... Depth = {depth}", flush=True)
    start = time.perf_counter()

    best = Engine(position, "b").get_level_move(request.args.get("level", "hard"))

    # Stop timer
    end = time.perf_counter()
    duration = end - start

    print("-" * 40)
    print(f"Depth          : {depth}")
    print(f"Execution time : {duration:.4f} seconds")
    print(f"Execution time : {duration * 1000:.2f} ms")
    print(f"Best move      : {best}")
    print("-" * 40, flush=True)

    with lock:
        if (games.get(key) is not game
                or len(game.moves_log) != revision
                or game.status != "ongoing"
                or game.turn != "b"):
            return jsonify(error="Outdated search"), 409

        if not best or best not in Engine(game, "b").order_moves(
            game.get_all_moves("b")
        ):
            return jsonify(error="Engine returned no legal move"), 500

        atlas_view.play(game, best, request.args.get("level", "hard"))
        return state(game, best)

@app.post("/api/restart")
def restart():
    with lock:
        if atlas_view.stale(current_game(), request.headers.get("X-Atlas-State")):
            return jsonify(error="Position changed"), 409
        games.pop(session.get("game_id"), None)
        return state(current_game())


if __name__ == "__main__":
    app.run()
