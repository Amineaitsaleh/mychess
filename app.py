import copy
from flask import Flask, render_template, request, jsonify
from backend.game import GameState
from backend.Engine import Engine
import time

app = Flask(__name__)

game = GameState()
engine = Engine(game, 'b')

@app.route('/')
def home():
    return render_template('index.html')


@app.route('/api/board', methods=['GET'])
def get_board():
    return jsonify({'board': game.board})
 

@app.route('/api/get_moves', methods=['POST'])
def get_all_moves():
    data = request.get_json()
    square = data.get('square')  # expecting {"row": x, "col": y}
    color = game.turn 
    
    moves = game.get_moves(square, color)

    return jsonify({'moves': moves})


@app.route('/api/move', methods=['POST'])
def move():
    try:
        data = request.get_json()
        if not data or 'move' not in data:
            return jsonify({"error": "Invalid move data"}), 400

        move = data['move']
        
        game.check_game_status(game.turn)
        game.make_move(move)
        game_over=None
        if game.status != "ongoing" :
            victoryType =  game.status
            winner = "Draw"
            if game.status == "checkmate" :
                winner = "withe" if game.turn == 'b' else "black"
            elif game.status == "drawn" :
                victoryType = "insufficient material"
            game_over={'winner':winner, 'victoryType':victoryType }
        print(game.status)
        return jsonify({
            'turn': game.turn,
            'check': game.is_in_check(game.turn),
            'gameOver': game_over,
            'history': game.moves_log
        })

    except Exception as e:
        print(e)
        return jsonify({"error": str(e)}), 500
    

@app.route('/api/engine_move', methods=['POST'])
def engine_move():
    game.status = game.check_game_status(game.turn)
    if game.status != "ongoing":
        return jsonify({"status": game.status})

    if game.turn != engine.color:
        return jsonify({"status": game.status, "error": "Not engine turn"}), 400

    engine.game_state = copy.deepcopy(game)
    start = time.time()
    best_move = engine.get_best_move_iterative(5)
    end = time.time()
    print("Execution time:", end - start, "seconds")
    if(best_move):
        game.make_move(best_move)
    else :
        print ("Erreur :", best_move)
   
    game_over=None
    if game.status != "ongoing" :
        victoryType =  game.status
        winner = "Draw"
        if game.status == "checkmate" :
            winner = "withe" if game.turn == 'b' else "black"
        elif game.status == "drawn" :
            victoryType = "insufficient material"
        game_over={'winner':winner, 'victoryType':victoryType }


    return jsonify({
        "move": best_move,
        "turn": game.turn,
        "check": game.is_in_check(game.turn),
        "gameOver": game_over,
        "history": game.moves_log,
    })

@app.route('/api/restart', methods=['POST'])
def restart():
    global game, engine

    # Reset game state
    game = GameState()
    engine = Engine(game, 'b')  

    return jsonify({
        "board": game.board,
        "turn": game.turn,
        "check": game.is_in_check(game.turn),
        "gameOver": None,
        "history": game.moves_log
    })
    
if __name__ == '__main__':
    app.run(debug=True)
