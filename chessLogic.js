// Initial board setup: 8x8 chessboard with pieces in their standard positions
export let board = [
  ['br', 'bn', 'bb', 'bq', 'bk', 'bb', 'bn', 'br'], // black pieces
  ['bp', 'bp', 'bp', 'bp', 'bp', 'bp', 'bp', 'bp'], 
  ['.' , '.' , '.' , '.' , '.' , '.' , '.' , '.' ], 
  ['.' , '.' , '.' , '.' , '.' , '.' , '.' , '.' ], 
  ['.' , '.' , '.' , '.' , '.' , '.' , '.' , '.' ],
  ['.' , '.' , '.' , '.' , '.' , '.' , '.' , '.' ],
  ['wp', 'wp', 'wp', 'wp', 'wp', 'wp', 'wp', 'wp'], 
  ['wr', 'wn', 'wb', 'wq', 'wk', 'wb', 'wn', 'wr']  // white pieces
];

// White starts
export let turn = 'w';

// Move function: updates the board and switches the turn
export function move(start,end) {
    board[end.row][end.col] = board[start.row][start.col];
    board[start.row][start.col] = '.';
    turn = turn === 'w' ? 'b' : 'w'; // toggle turn
}

// Get all possible moves for a piece at given square
export function getMoves(square){
    // Make sure it's the player's turn
    if(board[square.row][square.col][0] !== turn ) return null;

    let movesPiece = null;
    switch (board[square.row][square.col][1]){
        case 'p': movesPiece = pawnMoves(square ,turn); break;
        case 'r': movesPiece = rookMoves(square ,turn); break;
        case 'n': movesPiece = knightMoves(square ,turn); break;
        case 'b': movesPiece = bishopMoves(square ,turn); break;
        case 'q': movesPiece = queenMoves(square ,turn); break;
        case 'k': movesPiece = kingMoves(square ,turn); break;
    }
    return movesPiece;
}

// Pawn movement rules 
export function pawnMoves(square,color){
    let movesPossible = [] ;
    let direction = color == 'w' ? -1 : 1;
    let newRow = square.row + direction;

    // Move forward if empty
    if(newRow >= 0 && newRow <= 7 && board[newRow][square.col] === '.'){
        movesPossible.push({
            from: { row: square.row, col: square.col },
            to:   { row: newRow, col: square.col },
            type: "normal"
        });

        // Double move from initial row
        if((square.row === 6 && turn === 'w') || (square.row === 1 && turn === 'b')){
            if(board[newRow + direction][square.col] === '.'){
                movesPossible.push({
                    from: { row: square.row, col: square.col },
                    to:   { row: newRow + direction, col: square.col },
                    type: "normal"
                });
            }    
        }
    }
    
    // Capture diagonally
    let attackPositions = [
      { row: newRow, col: square.col - 1 },
      { row: newRow, col: square.col + 1 }
    ];

    for(let p of attackPositions){
        if(newRow >= 0 && newRow <= 7 && p.col>=0 && p.col<=7 && 
            board[p.row][p.col] !== '.' && board[p.row][p.col][0] !== turn  ){
            movesPossible.push({
                from: { row: square.row, col: square.col },
                to:   { row: p.row, col: p.col },
                type: "capture"
            });
        }
    } 
    return movesPossible; 
}

// Knight moves (L-shape)
function knightMoves(square ,color){
    let movesPossible = [] ;
    let directions = [
        { row: 2, col: -1 }, { row: 2, col: 1 },
        { row: 1, col: -2 }, { row: 1, col: 2 },
        { row: -1, col: -2 }, { row: -1, col: 2 },
        { row: -2, col: -1 }, { row: -2, col: 1 },
    ];

    for(let dir of directions){
        let newRow = square.row + dir.row ;
        let newCol = square.col + dir.col ;

        // must be inside board and not capturing same color
        if (newRow>=0 && newRow<=7 && newCol>=0 && newCol<=7 && board[newRow][newCol][0] != (color)){
            movesPossible.push({
                from: {row: square.row, col: square.col},
                to: {row: newRow, col: newCol},
                type: board[newRow][newCol] !== '.' ? "capture" : "normal"
            });
        }
    }
    return movesPossible;
}

// Bishop moves (diagonal)
function bishopMoves(square ,color){
    let bishopdirs = [
        { row: 1, col: 1 },
        { row: 1, col: -1 },
        { row: -1, col: 1 }, 
        { row: -1, col: -1 }
    ];
    return generateMovesInDirection(square ,bishopdirs ,color);
}

// Rook moves (straight lines)
function rookMoves(square ,color){
    let rookdirs = [
      { row: 1, col: 0 },
      { row: -1, col: 0 },
      { row: 0, col: 1 }, 
      { row: 0, col: -1 }
    ];
    return generateMovesInDirection(square ,rookdirs ,color);
}

// Queen moves (rook + bishop combined)
function queenMoves(square ,color){
    let queendirs = [
      { row: 1, col: 0 },{ row: -1, col: 0 },
      { row: 0, col: 1 },{ row: 0, col: -1 },
      { row: 1, col: 1 },{ row: 1, col: -1 },
      { row: -1, col: 1 },{ row: -1, col: -1 }
    ];
    return generateMovesInDirection(square ,queendirs ,color);
}

// King moves (1 square in any direction)
function kingMoves(square ,color) {
    let movesPossible = [];
    let directions = [
        { row: 1, col: 0 }, { row: -1, col: 0 },
        { row: 0, col: 1 }, { row: 0, col: -1 },
        { row: 1, col: 1 }, { row: 1, col: -1 },
        { row: -1, col: 1 }, { row: -1, col: -1 }
    ];

    for (let dir of directions) {
        let newRow = square.row + dir.row;
        let newCol = square.col + dir.col;

        // skip if outside board
        if (newRow < 0 || newRow > 7 || newCol < 0 || newCol > 7) continue;

        let target = board[newRow][newCol];

        // can move to empty or capture enemy
        if (target === '.' || target[0] !== color) {
            movesPossible.push({
                from: {row: square.row, col: square.col},
                to: {row: newRow, col: newCol},
                type: target !== '.' ? "capture" : "normal"
            });
        }
    }

    return movesPossible;
}

// Helper: moves in straight lines until blocked (for rook/bishop/queen)
function generateMovesInDirection(square ,directions ,color) {
    let movesPossible = [];
    for (let dir of directions) {
        let i = 1;
        while(true){
            let newRow = square.row + dir.row * i;
            let newCol = square.col + dir.col * i;

            // stop if outside board
            if(newRow < 0 || newRow > 7 || newCol < 0 || newCol > 7) break;

            let target = board[newRow][newCol];

            if(target === '.'){ 
                // empty square
                movesPossible.push({
                    from: {row: square.row, col: square.col},
                    to: {row: newRow, col: newCol},
                    type: "normal"
                });
            } else if(target[0] !== color){ 
                // capture enemy
                movesPossible.push({
                    from: {row: square.row, col: square.col},
                    to: {row: newRow, col: newCol},
                    type: "capture"
                });
                break; // stop after capture
            } else { 
                break; // blocked by own piece
            }
            i++;
        }
    }
    return movesPossible;
}

// Check if a color's king is attacked
export function isInCheck(color) {
    let kingPos = findKing(color);
    if (!kingPos) return false;

    let enemy = color === 'w' ? 'b' : 'w';

    // loop through all enemy pieces
    for (let i = 0; i < 8; i++) {
        for (let j = 0; j < 8; j++) {
            let p = board[i][j];
            if (p === '.' || p[0] !== enemy) continue;

            let sqr={row:i ,col:j};
            let movesPiece;

            // generate moves for enemy piece
            switch (p[1]) {
                case 'p': movesPiece = pawnAttackMoves(sqr, enemy); break;
                case 'r': movesPiece = rookMoves(sqr, enemy); break;
                case 'n': movesPiece = knightMoves(sqr, enemy); break;
                case 'b': movesPiece = bishopMoves(sqr, enemy); break;
                case 'q': movesPiece = queenMoves(sqr, enemy); break;
                case 'k': movesPiece = kingMoves(sqr, enemy); break;
            }

            // check if any move targets the king
            for (let mov of movesPiece) {
                if (mov.to.row === kingPos[0] && mov.to.col === kingPos[1]) {
                    return true; 
                }
            }
        }
    }

    return false;
}

// Find position of king for given color
function findKing(color) {
    for (let i = 0; i < 8; i++) {
        for (let j = 0; j < 8; j++) {
            if (board[i][j] === color + 'k') {
                return [i, j];
            }
        }
    }
    return null;
}

// Pawn attack moves only (for check detection)
function pawnAttackMoves(square, color) {
    let direction = color === 'w' ? -1 : 1;
    let attackSquare = [];
    let left = square.col - 1;
    let right = square.col + 1;
    let newRow = square.row + direction;

    if (newRow >= 0 && newRow <= 7) {
        if (left >= 0) {
            attackSquare.push({
                from: { row: square.row, col: square.col },
                to:   { row: newRow, col: left },
                type: "capture"
            });
        }

        if (right <= 7){
            attackSquare.push({
                from: { row: square.row, col: square.col },
                to:   { row: newRow, col: right },
                type: "capture"
            });
        }
    }

    return attackSquare;
}
