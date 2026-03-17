import playSound from './sounds.js';
import {startDrag ,stopDrag} from './dragevnt.js';
import {showGameOver} from './gameOver.js';
import {moveToNotation} from './SAN.js'

// Map to store each square element by row,col for quick access
const squaresMap = {};
// Map to store each  piece element by id for quick access
let peicesPosition= Array.from({length: 8}, ()=>Array(8).fill(null));
// Constant for square size in pixels
const SQUARE_SIZE = 55;
let check =false;
let color='w';
let moveNumber =1;

const moveList = document.getElementById('move-list');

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
export async function initPiece() {
    let res = await fetch('/api/board')
    let data = await res.json();
    let boardMatric = data.board;
    let nbrpieces =1;
    for (let row = 0; row < 8; row++) {
        for (let col = 0; col < 8; col++) {
            let p = boardMatric[row][col];
            if(p !== '.'){
                const img = document.createElement('img');
                img.src = `/static/assets/chess-peices/${p}.png`; // Set piece image
                img.id = `p${nbrpieces}`;
                peicesPosition[row][col]=`p${nbrpieces}`
                img.classList.add(`${p}`)
                img.style.left = `${col*SQUARE_SIZE}px`; // Position horizontally
                img.style.top = `${row*SQUARE_SIZE}px`;  // Position vertically
                img.ondragstart = e => e.preventDefault(); // Disable default drag behavior
                board.appendChild(img);
                nbrpieces++;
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
export async function movePiece(piece, move){
    // If move is invalid or doesn't have a target
    if(!move || !move.to){
        if(move?.illegal) playSound('illegal'); // Play illegal move sound
        piece.style.left = `${move.col * SQUARE_SIZE}px`; // Reset piece to original column
        piece.style.top = `${move.row * SQUARE_SIZE}px`;  // Reset piece to original row
        return; 
    }

    removeCapturedPiece(move); // Remove captured piece from the UI
    
    // Update piece position in the UI
    piece.style.left = `${move.to.col * SQUARE_SIZE}px`;
    piece.style.top = `${move.to.row * SQUARE_SIZE}px`;

    // Handle rook movement for castling
    if(move.type === 'castleK' || move.type === 'castleQ'){
        let rookFromCol = move.type === 'castleK' ? 7 : 0;
        let rookToCol   = move.type === 'castleK' ? 5 : 3;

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
            peicesPosition[move.from.row][rookToCol] = peicesPosition[move.from.row][rookFromCol];
            peicesPosition[move.from.row][rookFromCol] = null;
        }
    }
    // Play sounds depending on the move type
    if(check){
        playSound('check'); // King is in check
    } else if(move.type === 'castleK' || move.type === 'castleQ'){
        playSound('castle'); // Castling sound
    } else if(move.type === 'capture' || move.type === 'enpassant'){
        playSound('capture'); // Capture sound
    } else if (move.type === 'promotion'){
        playSound('promotion');// Promotion sound
    }
    else {
        playSound('move'); // Normal move sound
    }
}

// Remove captured piece from the board UI
function removeCapturedPiece(move) {
    if(peicesPosition[move.to.row][move.to.col]){
        document.getElementById(peicesPosition[move.to.row][move.to.col]).remove();
    }
    if(move.type =='enpassant'){
        let row = move.to.row + (color == 'b'? 1:-1)
        document.getElementById(peicesPosition[row][move.to.col]).remove();
        peicesPosition[row][move.to.col] = null;
    }
    peicesPosition[move.to.row][move.to.col] = peicesPosition[move.from.row][move.from.col];
    peicesPosition[move.from.row][move.from.col]= null;
}

function promotion(piece, move, color){
    stopDrag();

    return new Promise(resolve => {

        const files = ['q','r','b','n'];
        const promotionDiv = document.createElement('div');
        promotionDiv.classList.add('promotion-choices');

        const topPos = color === 'w'
            ? move.to.row * SQUARE_SIZE
            : move.to.row * SQUARE_SIZE - 3 * SQUARE_SIZE;

        promotionDiv.style.left = `${move.to.col * SQUARE_SIZE}px`;
        promotionDiv.style.top  = `${topPos}px`;

        files.forEach(p=>{
            const img = document.createElement('img');
            img.src = `/static/assets/chess-peices/${color}${p}.png`;
            img.classList.add('promotion-piece-option');

            img.onclick = (e)=>{
                e.stopPropagation();
                move.piece = p;
                piece.src = img.src;

                cleanup();
                resolve(move);   
            };
            promotionDiv.appendChild(img);
        });
        board.appendChild(promotionDiv);

        setTimeout(()=>{board.onclick = (e)=>{
            if(!promotionDiv.contains(e.target)){
                piece.style.left = `${move.from.col * SQUARE_SIZE}px`;
                piece.style.top = `${move.from.row * SQUARE_SIZE}px`;
                cleanup();
                resolve(null);
            }
        };}, 50);       

        function cleanup(){
            board.onclick = null;
            promotionDiv.remove();
            startDrag();
        }
    });
}

async function sendMove(move){
    try {
        let response = await fetch('/api/move', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ move })
        });

        if (!response.ok) {
            throw new Error(await response.text());
        }

        let data = await response.json();
            color = data.turn;
            check = data.check;
            
        return data;

    } catch(err){
        console.error("MOVE ERROR:", err);
    }
}

export async function playMove(piece, move){
    // Handle pawn promotion
    if(move.type === 'promotion'){
        move = await promotion(piece, move, color);
        if(!move) return 0; // If promotion was cancelled
    }
    let data = await sendMove(move);// Apply the move in the Chess logic
    await movePiece(piece ,move); // Update UI piece position based on move
    addMoveToHistory(move,data.history.length);
    if(data.gameOver){ 
        showGameOver(data.gameOver.winner, data.gameOver.victoryType, data.history.length); 
    }
    return 1
}
export async function engineTurn() {
    const engineData = await getEngineMove();
    if(!engineData || !engineData.move) return;

    const move = engineData.move;
    
    const piece = peicesPosition[move.from.row][move.from.col];
    const pieceElement = document.getElementById(piece);
    if(move.type === "promotion"){
        pieceElement.src =`/static/assets/chess-peices/${color}${move.piece}.png`;
    }
    await movePiece(pieceElement, move);
    addMoveToHistory(move,engineData.history.length);
    if(engineData.gameOver){ 
        showGameOver(engineData.gameOver.winner, engineData.gameOver.victoryType, engineData.history.length); 
    }
    color = engineData.turn; 
}

async function getEngineMove() {
    try {
        const response = await fetch('/api/engine_move', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            }
        });

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        const data = await response.json();
        check=data.check
        return data;

    } catch (err) {
        console.error("Error fetching engine move:", err);
        return null;
    }
}

export async function restartBoard() {
    try {
        const res = await fetch('/api/restart', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' }
        });

        const data = await res.json();
        board.innerHTML = "";
        peicesPosition = Array.from({length: 8}, ()=>Array(8).fill(null));
        await createChessBoard();
        await initPiece();  
        moveList.innerHTML =''  ;
        check =false;
        color='w';
        moveNumber =1;
        console.log("Board restarted!");
    } catch (err) {
        console.error("Error restarting board:", err);
    }
}

function addMoveToHistory(move,moveCount){
    if(moveCount % 2 !== 0){
        const num = document.createElement('div');
        num.className = 'move-number';
        num.innerText = moveNumber;
        moveList.appendChild(num);
        moveNumber++;
    }
    const m = document.createElement('div');
    m.className = 'move';
    m.innerText = moveToNotation(move);

    document.querySelectorAll('.move.active').forEach(el => {
        el.classList.remove('active');
    });
    
    m.classList.add('active'); // Highlight last
    moveList.appendChild(m);

    moveList.scrollTop = moveList.scrollHeight;

}
document.getElementById('btn').addEventListener('click',restartBoard)

