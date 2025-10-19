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
export let turn = 'w';  // Track current turn: 'w' for white, 'b' for black
export let enPassant = null; // Track en passant square
let  castle = {  // Track castling rights
    white : {
        king : true,
        leftRook : true,
        rightRook : true,
    },
    black : {
        king : true,
        leftRook : true,
        rightRook : true,
    }
}

// Apply a move and update board state
export function makeMove(move) {

    switch(move.type){
        case 'enpassant':
            board[enPassant.row][enPassant.col] = '.';  // Remove captured pawn
            break;
        case 'rightCastle': 
            board[move.from.row][5] = `${turn}r`; // Move rook during right castle
            board[move.from.row][7]= '.';         // Remove rook from original square
            break;
        case 'leftCastle':
            board[move.from.row][3] = `${turn}r`; // Move rook during left castle
            board[move.from.row][0]= '.';         // Remove rook from original square
            break;
        case 'double':
            enPassant = {row : move.to.row, col : move.to.col}; // Track double pawn move
            break; 
        default:
            enPassant = null; // Reset en passant
    }

    let color = turn === 'w' ? 'white' : 'black';

    // Update castling rights if king or rook moves
    if(move.piece === 'k') castle[color].king = false;
    if(move.piece === 'r'){
        if(move.from.col === 0) castle[color].leftRook = false;
        else if(move.from.col === 7) castle[color].rightRook = false;
    }
    
    // Move piece
    board[move.to.row][move.to.col] = `${turn}${move.piece}`;
    board[move.from.row][move.from.col] = '.';
    
    // Switch turn
    turn = turn === 'w' ? 'b' : 'w';
}

// Get all legal moves for a piece at given square
export function getMoves(square){
    if(board[square.row][square.col][0] !== turn ) return null; // Not player's turn

    let movesPiece = [];
    switch (board[square.row][square.col][1]){
        case 'p': movesPiece = pawnMoves(square ,turn); break;
        case 'r': movesPiece = rookMoves(square ,turn); break;
        case 'n': movesPiece = knightMoves(square ,turn); break;
        case 'b': movesPiece = bishopMoves(square ,turn); break;
        case 'q': movesPiece = queenMoves(square ,turn); break;
        case 'k':
            movesPiece = kingMoves(square ,turn);
            movesPiece.push(...getCastleMove(square ,turn)) // Add castle moves
            break;
    }
    return getSafeMoves(movesPiece ,turn); // Filter moves leaving king safe
}

// Pawn movement rules
export function pawnMoves(square,color){
    let possibleMoves = [] ;
    let direction = color == 'w' ? -1 : 1;
    let newRow = square.row + direction;


    if(newRow >= 0 && newRow <= 7 && board[newRow][square.col] === '.'){
        possibleMoves.push({
            piece : 'p',
            from: { row: square.row, col: square.col },
            to:   { row: newRow, col: square.col },
            type: "normal"
        });

        // Promotion check
        if(newRow === 0 || newRow === 7){
            possibleMoves.at(-1).type = "promotion";
        }

        // Double move from starting row
        if((square.row === 6 && color === 'w') || (square.row === 1 && color === 'b')){
            if(board[newRow + direction][square.col] === '.'){
                possibleMoves.push({
                    piece : 'p',
                    from: { row: square.row, col: square.col },
                    to:   { row: newRow + direction, col: square.col },
                    type: "double"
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
                
            possibleMoves.push({
                piece : 'p',
                from: { row: square.row, col: square.col },
                to:   { row: p.row, col: p.col },
                type: "capture"
            });
            if(p.row === 0 || p.row === 7){
                possibleMoves.at(-1).type = "promotion";
            }
        }

        // En passant capture
        if(enPassant && enPassant.row === square.row && enPassant.col === p.col){
            possibleMoves.push({
                piece : 'p',
                from: { row: square.row, col: square.col },
                to:   { row: p.row, col: p.col },
                type: "enpassant"
            });
        }
    } 
    return possibleMoves; 
}

// Knight moves (L-shape)
function knightMoves(square ,color){
    let possibleMoves = [] ;
    let directions = [
        { row: 2, col: -1 }, { row: 2, col: 1 },
        { row: 1, col: -2 }, { row: 1, col: 2 },
        { row: -1, col: -2 }, { row: -1, col: 2 },
        { row: -2, col: -1 }, { row: -2, col: 1 },
    ];

    for(let dir of directions){
        let newRow = square.row + dir.row ;
        let newCol = square.col + dir.col ;

        if (newRow>=0 && newRow<=7 && newCol>=0 && newCol<=7 && board[newRow][newCol][0] != (color)){
            possibleMoves.push({
                piece : 'n',
                from: {row: square.row, col: square.col},
                to: {row: newRow, col: newCol},
                type: board[newRow][newCol] !== '.' ? "capture" : "normal"
            });
        }
    }
    return possibleMoves;
}

// Bishop moves (diagonal)
function bishopMoves(square ,color){
    let bishopdirs = [
        { row: 1, col: 1 },
        { row: 1, col: -1 },
        { row: -1, col: 1 }, 
        { row: -1, col: -1 }
    ];
    return generateMovesInDirection('b', square, bishopdirs, color);
}

// Rook moves (straight lines)
function rookMoves(square ,color){
    let rookdirs = [
      { row: 1, col: 0 },
      { row: -1, col: 0 },
      { row: 0, col: 1 }, 
      { row: 0, col: -1 }
    ];
    return generateMovesInDirection('r', square ,rookdirs ,color);
}

// Queen moves (rook + bishop combined)
function queenMoves(square ,color){
    let queendirs = [
      { row: 1, col: 0 },{ row: -1, col: 0 },
      { row: 0, col: 1 },{ row: 0, col: -1 },
      { row: 1, col: 1 },{ row: 1, col: -1 },
      { row: -1, col: 1 },{ row: -1, col: -1 }
    ];
    return generateMovesInDirection('q', square ,queendirs ,color);
}

// King moves (1 square in any direction)
function kingMoves(square ,color) {
    let possibleMoves = [];
    let directions = [
        { row: 1, col: 0 }, { row: -1, col: 0 },
        { row: 0, col: 1 }, { row: 0, col: -1 },
        { row: 1, col: 1 }, { row: 1, col: -1 },
        { row: -1, col: 1 }, { row: -1, col: -1 }
    ];

    for (let dir of directions) {
        let newRow = square.row + dir.row;
        let newCol = square.col + dir.col;

        if (newRow < 0 || newRow > 7 || newCol < 0 || newCol > 7) continue;

        let target = board[newRow][newCol];

        if (target === '.' || target[0] !== color) {
            possibleMoves.push({
                piece : 'k',
                from: {row: square.row, col: square.col},
                to: {row: newRow, col: newCol},
                type: target !== '.' ? "capture" : "normal"
            });
        }
    }
    return possibleMoves;
}

// Castle logic
function getCastleMove(square ,color){
    let possibleMoves = [];
    color = color === 'w' ? 'white' : 'black';
    if(castle[color].king){
        let pathClear = true;
        let enemy = color === 'white' ? 'b' : 'w';

        // Right-side castle
        if(castle[color].rightRook){
            for(let i =5 ;i<=6;i++){
                if(!isSafeSquare([square.row,i],enemy) || board[square.row][i] !== '.'){
                    pathClear = false;
                    break;
                }
            }
            if(pathClear){
                possibleMoves.push({
                    piece : 'k',
                    from: {row: square.row, col: square.col},
                    to: {row:square.row, col: 6},
                    type: "rightCastle"
                });
            }
        }

        // Left-side castle
        pathClear = true;
        if(castle[color].leftRook){
            for(let i =1 ;i<=3;i++){
                if(!isSafeSquare([square.row,i],enemy) || board[square.row][i] !== '.'){
                    pathClear = false;
                    break;
                }
            }
            if(pathClear){
                possibleMoves.push({
                    piece : 'k',
                    from: {row: square.row, col: square.col},
                    to: {row:square.row, col: 2},
                    type: "leftCastle"
                });
            }
        }
    }
    return possibleMoves;
}

// Generate moves in straight lines until blocked (used by rook, bishop, queen)
function generateMovesInDirection(piece, square ,directions ,color) {
    let possibleMoves = [];
    for (let dir of directions) {
        let i = 1;
        while(true){
            let newRow = square.row + dir.row * i;
            let newCol = square.col + dir.col * i;

            if(newRow < 0 || newRow > 7 || newCol < 0 || newCol > 7) break;

            let target = board[newRow][newCol];

            if(target === '.'){ 
                possibleMoves.push({
                    piece : piece,
                    from: {row: square.row, col: square.col},
                    to: {row: newRow, col: newCol},
                    type: "normal"
                });
            } else if(target[0] !== color){ 
                possibleMoves.push({
                    piece : piece,
                    from: {row: square.row, col: square.col},
                    to: {row: newRow, col: newCol},
                    type: "capture"
                });
                break;
            } else { 
                break;
            }
            i++;
        }
    }
    return possibleMoves;
}

// Check if king is in check
export function isInCheck(color=turn) {
    let kingPos = findKing(color);
    if (!kingPos) return false;
    let enemy = color === 'w' ? 'b' : 'w';
    return !isSafeSquare(kingPos, enemy)
}

// Check if a square is safe from enemy attacks
function isSafeSquare(square, color){
    for (let i = 0; i < 8; i++) {
        for (let j = 0; j < 8; j++) {
            let p = board[i][j];
            if (p === '.' || p[0] !== color) continue;

            let sqr={row:i ,col:j};
            let movesPiece;

            switch (p[1]) {
                case 'p': movesPiece = pawnAttackMoves(sqr, color); break;
                case 'r': movesPiece = rookMoves(sqr, color); break;
                case 'n': movesPiece = knightMoves(sqr, color); break;
                case 'b': movesPiece = bishopMoves(sqr, color); break;
                case 'q': movesPiece = queenMoves(sqr, color); break;
                case 'k': movesPiece = kingMoves(sqr, color); break;
            }

            for (let mov of movesPiece) {
                if (mov.to.row === square[0] && mov.to.col === square[1]) {
                    return false; 
                }
            }
        }
    }
    return true;
}

// Apply a move and return captured piece
function applyMove(move) {
    let captured = board[move.to.row][move.to.col];
    board[move.to.row][move.to.col] = board[move.from.row][move.from.col];
    board[move.from.row][move.from.col] = '.';
    return captured;
}

// Undo a move using captured piece
function undoMove(move, captured) {
    board[move.from.row][move.from.col] = board[move.to.row][move.to.col];
    board[move.to.row][move.to.col] = captured;
}

// Filter moves that leave king safe
export function getSafeMoves(moves, color) {
    let safeMoves = [];
    for (let move of moves) {
        let captured = applyMove(move);
        if (!isInCheck(color)) {
            safeMoves.push(move);
        }
        undoMove(move, captured);
    }
    return safeMoves;
}

// Find king's position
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

// Generate pawn attack moves (used for check detection)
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
