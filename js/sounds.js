// Object storing all game sounds 
const sounds = {
    move: new Audio('assets/sounds/move.mp3'),   // Sound when a normal move is made
    capture: new Audio('assets/sounds/capture.mp3'),      // Sound when a piece is captured
    castle: new Audio('assets/sounds/castle.mp3'),        // Sound when castling occurs
    check: new Audio('assets/sounds/check.mp3'),     // Sound when a move puts opponent in check
    start: new Audio('assets/sounds/game-start.mp3'),     // Sound when a game starts
    end: new Audio('assets/sounds/game-end.mp3'),         // Sound when the game ends
    illegal: new Audio('assets/sounds/illegal.mp3'),       // Sound for an illegal move attempt
    promotion: new Audio('assets/sounds/promote.mp3')       // Sound when a pawne promoted
};

// Function to play a sound based on its name key
export function playSound(name){
    const sound = sounds[name];   // Get the Audio object from the sounds map
    if(sound) sound.play();        // Play the sound if it exists
}
