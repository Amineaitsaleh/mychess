// Object storing all game sounds 
const sounds = {
    move: new Audio('sounds/move-opponent.mp3'),   // Sound when a normal move is made
    capture: new Audio('sounds/capture.mp3'),      // Sound when a piece is captured
    castle: new Audio('sounds/castle.mp3'),        // Sound when castling occurs
    check: new Audio('sounds/move-check.mp3'),     // Sound when a move puts opponent in check
    start: new Audio('sounds/game-start.mp3'),     // Sound when a game starts
    end: new Audio('sounds/game-end.mp3'),         // Sound when the game ends
    illegal: new Audio('sounds/illegal.mp3')       // Sound for an illegal move attempt
};

// Function to play a sound based on its name key
export function playSound(name){
    const sound = sounds[name];   // Get the Audio object from the sounds map
    if(sound) sound.play();        // Play the sound if it exists
}
