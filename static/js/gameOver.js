import {restartBoard} from './UI.js'
// Game Over UI logic
    const gameOverModal = document.getElementById('game-over-modal');
    const modalWinner = document.getElementById('modal-winner');
    const modalVictoryType = document.getElementById('modal-victory-type');
    const modalMoveSummary = document.getElementById('modal-move-summary');
    const restartBtn = document.getElementById('modal-restart-btn');
    const analyzeBtn = document.getElementById('modal-analyze-btn');
    const closeBtn = document.getElementById('modal-close-btn');

    export function showGameOver(winner, victoryType , moveCount) {
        if (!gameOverModal) return;
        
        if (winner === 'Draw') {
            modalWinner.textContent = 'Draw';
            modalWinner.style.color = 'var(--text-main)'; // White/gray text instead of gold
            modalVictoryType.textContent = `by ${victoryType}`;
        } else {
            modalWinner.textContent = `${winner} Wins`;
            modalWinner.style.color = 'var(--primary-color)'; // Gold text
            modalVictoryType.textContent = `by ${victoryType}`;
        }

        if (modalMoveSummary) {
 
            modalMoveSummary.textContent = `Game ended after ${moveCount} moves.`;
        }

        gameOverModal.classList.remove('hidden');
    };

    if (restartBtn) {
        restartBtn.addEventListener('click', () => {
            gameOverModal.classList.add('hidden');
            restartBoard()
        });
    }

    if (analyzeBtn) {
        analyzeBtn.addEventListener('click', () => {
            gameOverModal.classList.add('hidden');
            console.log("Analyze Game clicked");
        });
    }

    if (closeBtn) {
        closeBtn.addEventListener('click', () => {
            gameOverModal.classList.add('hidden');
        });
    }
    