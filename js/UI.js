import * as Chess from './chessLogic.js';
import * as Sounds from './sounds.js';
import {startDrag ,stopDrag} from './dragevnt.js';

// Map to store each square element by row,col for quick access
const squaresMap = {};

// Constant for square size in pixels
const SQUARE_SIZE = 60;

// Reference to the chessboard container
export let board = document.querySelector('.chessboard');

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
                img.src = `../assets/chess-peices/${p}.png`; // Set piece image
                img.classList.add(`${p}`)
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
        if (move.type === "capture" || move.type === "enpassant" || move.type === "promotion") {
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
// Move a piece on the board UI based on a Chess move object
export function movePiece(piece, move){
    // If move is invalid or doesn't have a target
    if(!move || !move.to){
        if(move?.illegal) Sounds.playSound('illegal'); // Play illegal move sound
        piece.style.left = `${move.col * SQUARE_SIZE}px`; // Reset piece to original column
        piece.style.top = `${move.row * SQUARE_SIZE}px`;  // Reset piece to original row
        return; 
    }

    // Handle pawn promotion
    if(move.type === 'promotion'){
        promotion(piece, move, Chess.turn);
        return;
    }

    // Apply the move in the Chess logic
    Chess.makeMove(move);
    removeCapturedPiece(move); // Remove captured piece from the UI

    // Update piece position in the UI
    piece.style.left = `${move.to.col * SQUARE_SIZE}px`;
    piece.style.top = `${move.to.row * SQUARE_SIZE}px`;

    // Handle rook movement for castling
    if(move.type === 'rightCastle' || move.type === 'leftCastle'){
        let rookFromCol = move.type === 'rightCastle' ? 7 : 0;
        let rookToCol   = move.type === 'rightCastle' ? 5 : 3;

        // Find the rook in the DOM
        const rook = Array.from(document.querySelectorAll('img')).find(p => {
            let left = parseInt(p.style.left) / SQUARE_SIZE;
            let top  = parseInt(p.style.top) / SQUARE_SIZE;
            return top === move.from.row && left === rookFromCol;
        });

        // Move the rook 
        if(rook){
            rook.style.left = `${rookToCol * SQUARE_SIZE}px`;
            rook.style.top  = `${move.from.row * SQUARE_SIZE}px`;
        }
    }

    // Play sounds depending on the move type
    if(Chess.isInCheck()){
        Sounds.playSound('check'); // King is in check
    } else if(move.type === 'rightCastle' || move.type === 'leftCastle'){
        Sounds.playSound('castle'); // Castling sound
    } else if(move.type === 'capture' || move.type === 'enpassant'){
        Sounds.playSound('capture'); // Capture sound
    } else {
        Sounds.playSound('move'); // Normal move sound
    }
}

// Remove captured piece from the board UI
function removeCapturedPiece(move) {
    // Only remove a piece if the move is a capture or en passant
    if(move.type !== 'capture' && move.type !== 'enpassant') return;
    // Find piece at destination square
    let existingPiece = Array.from(document.querySelectorAll('img')).find(p => {
        let left = parseInt(p.style.left) / SQUARE_SIZE;
        let top = parseInt(p.style.top) / SQUARE_SIZE;
        return top === move.to.row && left === move.to.col;
    });

    // Special case: en passant capture
    if (move.type === 'enpassant' && Chess.enPassant) {
        existingPiece = Array.from(document.querySelectorAll('img')).find(p => {
            let left = parseInt(p.style.left) / SQUARE_SIZE;
            let top = parseInt(p.style.top) / SQUARE_SIZE;
            return left === Chess.enPassant.col && top === Chess.enPassant.row;
        });
    }

    // Remove the captured piece from the DOM
    if (existingPiece){ 
        existingPiece.remove();
        console.log(move);
    }
}

// Handle pawn promotion UI and logic
function promotion(piece, move, color) {
    stopDrag(); // Temporarily disable dragging
    const files = ['q', 'r', 'b', 'n']; // Promotion options
    const promotionDiv = document.createElement('div');
    promotionDiv.classList.add('promotion-choices');

    // Set position of the promotion div near the pawn
    const topPos = color === 'w'
        ? move.to.row * SQUARE_SIZE 
        : move.to.row * SQUARE_SIZE - 3 * SQUARE_SIZE;  

    promotionDiv.style.left = `${move.to.col * SQUARE_SIZE}px`;
    promotionDiv.style.top = `${topPos}px`;

    // Create image buttons for each promotion option
    files.forEach(p => {
        const img = document.createElement('img');
        img.src = `assets/chess-peices/${color}${p}.png`;
        img.classList.add('promotion-piece-option');
        img.dataset.piece = p;
        promotionDiv.appendChild(img);
    });
    board.appendChild(promotionDiv);

    // Wait a short moment, then listen for player's choice
    setTimeout(() => {
        function onBoardClick(e) {
            if (e.target.classList.contains('promotion-piece-option')) {
                // Player selected a promotion piece
                const p = e.target.dataset.piece;
                piece.src = `assets/chess-peices/${color}${p}.png`; // Update piece image
                move.piece = p;
                Chess.makeMove(move) // Apply move in game logic
                removeCapturedPiece(move);
                piece.style.left = `${move.to.col * SQUARE_SIZE}px`;
                piece.style.top = `${move.to.row * SQUARE_SIZE}px`;
                if (Chess.isInCheck())  Sounds.playSound('check');
                else                    Sounds.playSound('promotion');
                
            } else if (!promotionDiv.contains(e.target)) {
                // Clicked outside promotion options: revert pawn
                piece.style.left = `${move.from.col * SQUARE_SIZE}px`;
                piece.style.top = `${move.from.row * SQUARE_SIZE}px`;
            }
            promotionDiv.remove();
            board.removeEventListener('click', onBoardClick);
            startDrag(); // Re-enable dragging
        }
        board.addEventListener('click', onBoardClick);
    }, 50);
}
