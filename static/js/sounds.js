// Object storing all game sounds 
const sounds = {
    move: new Audio('/static/assets/sounds/move.mp3'),   // Sound when a normal move is made
    capture: new Audio('/static/assets/sounds/capture.mp3'),      // Sound when a piece is captured
    castle: new Audio('/static/assets/sounds/castle.mp3'),        // Sound when castling occurs
    check: new Audio('/static/assets/sounds/check.mp3'),     // Sound when a move puts opponent in check
    start: new Audio('/static/assets/sounds/game-start.mp3'),     // Sound when a game starts
    end: new Audio('/static/assets/sounds/game-end.mp3'),         // Sound when the game ends
    illegal: new Audio('/static/assets/sounds/illegal.mp3'),       // Sound for an illegal move attempt
    promotion: new Audio('/static/assets/sounds/promote.mp3')       // Sound when a pawne promoted
};

// Function to play a sound based on its name key
export default function playSound(name){
    const sound = sounds[name];   // Get the Audio object from the sounds map
    if(sound) sound.play();        // Play the sound if it exists
}
