import * as Chess from './chessLogic.js';
import * as Sounds from './sounds.js';

// Map to store each square element by row,col for quick access
const squaresMap = {};

// Constant for square size in pixels
const SQUARE_SIZE = 60;

// Reference to the chessboard container
let board = document.querySelector('.chessboard');

// Function to create the chessboard squares
export function createChessBoard() {
    const files = ['a','b','c','d','e','f','g','h'];
    for(let row=8; row>=1; row--) {
        const rowDiv = document.createElement('div');
        rowDiv.classList.add('row');
    
        for(let col=0; col<8; col++) {
            const square = document.createElement('div');
            square.classList.add('square');
            square.classList.add((row + col) % 2 === 0 ? 'white' : 'black'); // Set color automatically
            square.dataset.row = 8-row; // store row index
            square.dataset.col = col;    // store column index

            const fileLabel = document.createElement('span');
            const rankLabel = document.createElement('span');
              // Add file (a-h) label on the bottom row
            if(row === 1){
                fileLabel.textContent = files[col];
                fileLabel.classList.add('file-label');
                square.appendChild(fileLabel);
            }

            // Add rank (1-8) label on the left column
            if(col === 0){
                rankLabel.textContent = row;
                rankLabel.classList.add('rank-label');
                square.appendChild(rankLabel);
            }

            rowDiv.appendChild(square);

            // Store the square in the map for quick access
            squaresMap[`${8-row},${col}`] = square;
        }
        board.appendChild(rowDiv);
    }
}

// Function to initialize pieces on the board
export function initPiece() {
    for (let row = 0; row < 8; row++) {
        for (let col = 0; col < 8; col++) {
            let p = Chess.board[row][col];
            if(p !== '.'){
                const img = document.createElement('img');
                img.src = `chess-peices/${p}.png`; // Set piece image
                img.style.left = `${col*SQUARE_SIZE}px`; // Position horizontally
                img.style.top = `${row*SQUARE_SIZE}px`;  // Position vertically
                img.ondragstart = e => e.preventDefault(); // Disable default drag behavior
                board.appendChild(img);
            }
        }
    }
}

// Function to get the square position from a piece
export function getSquarePosition(piece) {
    const rect = piece.getBoundingClientRect();
    const boardRect = board.getBoundingClientRect();
    const centerX = rect.left + rect.width / 2;
    const centerY = rect.top + rect.height / 2;

    const x = Math.floor((centerY - boardRect.top) / SQUARE_SIZE);
    const y = Math.floor((centerX - boardRect.left) / SQUARE_SIZE);

    return {
        row: x,
        col: y
    };
}

// Function to highlight possible moves for a piece
export function highlightMoves(moves) {
    if(!moves) return;

    moves.forEach(move => { 
        const square = squaresMap[`${move.to.row},${move.to.col}`];
        if (!square) return;

        let marker;
        if (move.type === "capture") {
            // Use icon for capture move
            marker = document.createElement('i');
            marker.classList.add('fa-regular', 'fa-circle', 'fa-lg', 'point', 'attack');
        } else {
            // Use simple dot for normal move
            marker = document.createElement('div');
            marker.classList.add('point');
        }

        square.appendChild(marker);
    });
}

// Function to remove all move highlights
export function clearHighlights() {
    document.querySelectorAll('.square .point, .square .attack').forEach(el => el.remove());
}

// Function to get the closest square from piece
export function getclosestSquare(mouseX, mouseY){
    const boardRect = board.getBoundingClientRect();
    const col = Math.floor((mouseX - boardRect.left) / SQUARE_SIZE);
    const row = Math.floor((mouseY - boardRect.top) / SQUARE_SIZE);

    // Clamp values to the board boundaries
    const safeCol = Math.max(0, Math.min(7, col));
    const safeRow = Math.max(0, Math.min(7, row));

    const square = squaresMap[`${safeRow},${safeCol}`];
    return square;
}

// Move a piece element to a square
export function movePiece(piece, position ,illegal=null){
    if(!illegal){
        let existingPiece = Array.from(document.querySelectorAll('img')).find(p => {
            let left = parseInt(p.style.left) / SQUARE_SIZE;
            let top = parseInt(p.style.top) / SQUARE_SIZE;
            return top === position.row && left === position.col;
        });
        
        if(existingPiece){
            existingPiece.remove();
            Sounds.playSound('capture');
        }
        else{
            Sounds.playSound('move');
        }
    }
    else{
        Sounds.playSound('illegal')
    }
    piece.style.left = `${position.col*SQUARE_SIZE}px`;
    piece.style.top = `${position.row*SQUARE_SIZE}px`;
}
