let board = [
  ['br', 'bn', 'bb', 'bq', 'bk', 'bb', 'bn', 'br'],
  ['bp', 'bp', 'bp', 'bp', 'bp', 'bp', 'bp', 'bp'],
  ['.' , '.' , '.' , '.' , '.' , '.' , '.' , '.'] ,
  ['.' , '.' , '.' , '.' , '.' , '.' , '.' , '.'] ,
  ['.' , '.' , '.' , '.' , '.' , '.' , '.' , '.'] ,
  ['.' , '.' , '.' , '.' , '.' , '.' , '.' , '.'] ,
  ['wp', 'wp', 'wp', 'wp', 'wp', 'wp', 'wp', 'wp'],
  ['wr', 'wn', 'wb', 'wq', 'wk', 'wb', 'wn', 'wr']
];

function createBoard() {
    let i = 1;
    for (let l = 0; l < 8; l++) {
        for (let c = 0; c < 8; c++) {
            let p = board[l][c];
            if(p !== '.'){
                let img = document.createElement('img');
                img.src = `chess-peices/${p}.png`;
                img.id = `piece-${i}`;
                document.getElementById(`sqr${i}`).appendChild(img);
            }
        i++;
        }
    }
}
createBoard();
let squares = document.querySelectorAll('.square');
let pieces = document.querySelectorAll('img');
let currentPiece = null;
let posX = 0, posY = 0;

pieces.forEach(piece => {
    piece.ondragstart = e => e.preventDefault();

    piece.addEventListener('mousedown', (e) => {
        currentPiece = piece;
        currentPiece.classList.add('dragging');

        const pieceRect = piece.getBoundingClientRect();
        posX = e.clientX - pieceRect.left;
        posY = e.clientY - pieceRect.top;
    
    });
});

document.addEventListener('mousemove', (e) => {
    if (currentPiece) {
        const boardRect = document.querySelector('.chessboard').getBoundingClientRect();
        currentPiece.style.left = `${e.clientX - posX - boardRect.left}px`;
        currentPiece.style.top = `${e.clientY - posY - boardRect.top}px`;
    }
});

document.addEventListener('mouseup', (e) => {
    if(currentPiece){
        currentPiece.classList.remove('dragging');
        currentPiece.style.zIndex = '';

        let closest = squares[0];
        let minDist = Infinity;

        const chessboard = document.querySelector('.chessboard');
        const boardRect = chessboard.getBoundingClientRect();
        const pieceRect = currentPiece.getBoundingClientRect();

        const pieceCenterX = pieceRect.left + pieceRect.width/2 - boardRect.left;
        const pieceCenterY = pieceRect.top + pieceRect.height/2 - boardRect.top;

        squares.forEach(square => {
            const squareRect = square.getBoundingClientRect();
            const squareCenterX = squareRect.left + squareRect.width/2 - boardRect.left;
            const squareCenterY = squareRect.top + squareRect.height/2 - boardRect.top;

            const dist = Math.hypot(squareCenterX - pieceCenterX, squareCenterY - pieceCenterY);

            if(dist < minDist){
                minDist = dist;
                closest = square;
            }
        });

        const rect = closest.getBoundingClientRect();
        currentPiece.style.left = `${rect.left + rect.width/2 - currentPiece.offsetWidth/2 - boardRect.left}px`;
        currentPiece.style.top = `${rect.top + rect.height/2 - currentPiece.offsetHeight/2 - boardRect.top}px`;

        currentPiece = null;
    }
});
