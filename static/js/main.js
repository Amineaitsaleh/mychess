import * as drag from './dragevnt.js';  // Import drag & drop logic
import * as boardUI from './UI.js';      // Import board UI 

// Create the chessboard squares and labels
boardUI.createChessBoard();

// Initialize the pieces on the board according to the chess logic
boardUI.initPiece();

// Enable drag & drop functionality for the pieces
drag.initDragAndDrop();

