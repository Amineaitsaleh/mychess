import * as boardUI from './UI.js';
import playSound from './sounds.js';

let board= boardUI.board; // Reference to the chessboard container
let dragEnabled = true;

export function stopDrag() {
  dragEnabled = false;
}

export function startDrag() {
  dragEnabled = true;
}

// Initialize drag & drop functionality for chess pieces
export function initDragAndDrop() {
    
    let currentPiece = null; // Currently dragged piece
    let movesp = null;       // Possible moves for the selected piece
    let closest = null;      // Closest square to the mouse
    let start = null;        // Starting square of the dragged piece
    let end = null ;
    let offsetX = 0, offsetY = 0; // Mouse offset inside the piece

    // Mouse down event: start dragging a piece
    board.addEventListener('mousedown', async(e) => {
        if(!dragEnabled) return;// Exit if drag functionality is disabled
        if(e.target.tagName === 'IMG'){ // Only if a piece is clicked
            currentPiece = e.target;
            currentPiece.classList.add('dragging');

            const pieceRect = currentPiece.getBoundingClientRect();
            offsetX = e.clientX - pieceRect.left; // Store mouse offset
            offsetY = e.clientY - pieceRect.top;
            start = boardUI.getSquarePosition(currentPiece); // Get the start square
            console.log('Start Square:', start);
            movesp = await getMoves(start);                 // Get possible moves
            console.log(movesp);
            boardUI.highlightMoves(movesp);                // Highlight possible squares
        }
    });

    // Mouse move event: move the piece along with the mouse
    document.addEventListener('mousemove', (e) => {
        if(!dragEnabled) return;// Exit if drag functionality is disabled
        if (currentPiece) {
            const boardRect = board.getBoundingClientRect();

            // Move the piece with mouse while keeping it inside the board boundaries
            currentPiece.style.left = `${Math.max(0, Math.min(e.clientX - offsetX - boardRect.left, 7*60))}px`;
            currentPiece.style.top  = `${Math.max(0, Math.min(e.clientY - offsetY - boardRect.top, 7*60))}px`;

            // Remove previous hovered highlight
            if(closest) closest.classList.remove('hovered');

            // Find the closest square under the mouse
            closest = boardUI.getclosestSquare(e.clientX, e.clientY);
            closest.classList.add('hovered');
        }
    });

    // Mouse up event: drop the piece
    document.addEventListener('mouseup',async (e) => {
        if(!dragEnabled) return; // Exit if drag functionality is disabled
        if(currentPiece){
            currentPiece.classList.remove('dragging'); // Remove visual dragging effect

            let move;
            if(closest && movesp){
                // Determine the target square where the piece is dropped
                end = { row: parseInt(closest.dataset.row), col: parseInt(closest.dataset.col) };
                
                // Find the corresponding legal move for this drop
                move = movesp.find(move => {
                    return move.to.row === end.row && move.to.col === end.col
                })
            } 

            if(!move) {
                // If the drop doesn't match a legal move
                if(closest && ((closest.dataset.row != start.row) || (closest.dataset.col != start.col))){
                    playSound('illegal'); // Play illegal move sound
                }
                currentPiece.style.left = `${start.col * 55}px`; // Reset piece to original column
                currentPiece.style.top = `${start.row * 55}px`;  // Reset piece to original row 

            }
            else {
                if(await boardUI.playMove(currentPiece, move))    // Update UI and apply the move in the logic
                    boardUI.engineTurn();                   // Trigger engine's turn after player's move
        
            }

            // Reset drag state and visual highlights
            if(closest) closest.classList.remove('hovered'); // Remove hover effect from last square
            boardUI.clearHighlights(); // Remove all move highlights        
            currentPiece = closest = movesp = start = end = null; // Clear drag variables
        }
    });
}
async function getMoves(square) {
    try {
        let response = await fetch('/api/get_moves', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({square})
        });
        let data = await response.json();
        return data.moves; 
    } catch (err) {
        console.error(err);
    }
}

