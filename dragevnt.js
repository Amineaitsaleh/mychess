import * as boardUI from './UI.js';
import * as Chess from './chessLogic.js';

// Initialize drag & drop functionality for chess pieces
export function initDragAndDrop(board) {
    let currentPiece = null; // Currently dragged piece
    let movesp = null;       // Possible moves for the selected piece
    let closest = null;      // Closest square to the mouse
    let start = null;        // Starting square of the dragged piece
    let offsetX = 0, offsetY = 0; // Mouse offset inside the piece

    // Mouse down event: start dragging a piece
    board.addEventListener('mousedown', (e) => {
        if(e.target.tagName === 'IMG'){ // Only if a piece is clicked
            currentPiece = e.target;
            currentPiece.classList.add('dragging');

            const pieceRect = currentPiece.getBoundingClientRect();
            offsetX = e.clientX - pieceRect.left; // Store mouse offset
            offsetY = e.clientY - pieceRect.top;

            start = boardUI.getSquarePosition(currentPiece); // Get the start square
            movesp = Chess.getMoves(start);                 // Get possible moves
            boardUI.highlightMoves(movesp);                // Highlight possible squares
        }
    });

    // Mouse move event: move the piece along with the mouse
    document.addEventListener('mousemove', (e) => {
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
    document.addEventListener('mouseup', (e) => {
        if(currentPiece){
            currentPiece.classList.remove('dragging');

            // Check if the drop square is valid (highlighted)
            if(closest && (closest.querySelector('.point') || closest.querySelector('.attack'))){
                let end = { row: parseInt(closest.dataset.row), col: parseInt(closest.dataset.col) };
                Chess.move(start ,end);               // Update chess logic
                boardUI.movePiece(currentPiece ,end); // Update UI piece position
            }
            else{
                // Illegal move: return the piece to its original square
                boardUI.movePiece(currentPiece,start,1);
            }
            // Reset drag state
            currentPiece = movesp = null;
            if(closest) closest.classList.remove('hovered');
            boardUI.clearHighlights(); // Remove all move highlights
        }
    });
}
