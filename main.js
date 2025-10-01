import * as drag from './dragevnt.js';  // Import drag & drop logic
import * as boardUI from './UI.js';      // Import board UI helpers

// Select the chessboard container
let board = document.querySelector('.chessboard');

// Create the chessboard squares and labels
boardUI.createChessBoard(board);

// Initialize the pieces on the board according to the chess logic
boardUI.initPiece(board);

// Enable drag & drop functionality for the pieces
drag.initDragAndDrop(board);
