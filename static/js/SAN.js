
// Helper function: row/col -> chess square (e.g., 0,0 -> a8)
function toSquareNotation(row, col) {
    const files = ['a','b','c','d','e','f','g','h'];
    const ranks = ['8','7','6','5','4','3','2','1'];
    return `${files[col]}${ranks[row]}`;
}

// Convert move object to simple notation
export function moveToNotation(move) {
    // move = {from:{row,col}, to:{row,col}, piece:'P', captured:false, promotion:'Q', type:'castleK'}
    if(!move) return '';

    // Castling
    if(move.type === 'castleK') return 'O-O';
    if(move.type === 'castleQ') return 'O-O-O';

    // Normal move
    let from = toSquareNotation(move.from.row, move.from.col);
    let to   = toSquareNotation(move.to.row, move.to.col);
    let piece = move.piece.toUpperCase(); // P, N, B, R, Q, K

    let notation = '';

    // Pawns: don't write piece letter
    if(piece === 'P') {
        notation += move.type=='capture' ? `${from[0]}x${to}` : `${to}`;
    } else if (move.type=='promotion'){ // Promotion
        notation += move.type=='capture' ? `${from[0]}x${to}` : `${to}`;
        notation += `=${piece}`;
    }
    else {
        notation += piece;
        notation += move.type=='capture' ? `x${to}` : `${to}`;
    }



    return notation;
}