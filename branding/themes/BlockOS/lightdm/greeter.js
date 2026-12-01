// BlockOS LightDM WebKit Greeter JavaScript
// Block-building style login screen interactions

// Sound effects
const sounds = {
    click: null,
    notification: null,
    blockPlace: null,
    blockBreak: null
};

// DOM elements
let loginForm, passwordInput, loginButton, powerButton, a11yButton;
let sessionSelector, languageSelector, greeting, usernameEl;

// State
let highContrast = false;
let particles = [];

// ============================================================
// Initialization
// ============================================================

document.addEventListener('DOMContentLoaded', () => {
    // Initialize sound effects
    initSounds();

    // Get DOM elements
    loginForm = document.getElementById('loginForm');
    passwordInput = document.getElementById('password');
    loginButton = document.getElementById('loginButton');
    powerButton = document.getElementById('powerButton');
    a11yButton = document.getElementById('a11yButton');
    sessionSelector = document.getElementById('sessionSelector');
    languageSelector = document.getElementById('languageSelector');
    greeting = document.getElementById('greeting');
    usernameEl = document.getElementById('username');

    // Set up event listeners
    setupEventListeners();

    // Create background particles
    createParticles();

    // Focus password input
    passwordInput.focus();

    // Check for saved high contrast preference
    if (localStorage.getItem('highContrast') === 'true') {
        toggleHighContrast();
    }

    // Greet user based on time
    updateGreeting();
});

// ============================================================
// Sound System
// ============================================================

function initSounds() {
    // Create audio context for web audio API (for synthetic sounds)
    try {
        sounds.ctx = new (window.AudioContext || window.webkitAudioContext)();
    } catch (e) {
        console.warn('Web Audio API not available');
    }

    // Create synthetic click sound (square wave beep)
    sounds.click = createClickSound();
    sounds.notification = createNotificationSound();
    sounds.blockPlace = createBlockPlaceSound();
    sounds.blockBreak = createBlockBreakSound();
}

function createClickSound() {
    if (!sounds.ctx) return null;
    return () => {
        const osc = sounds.ctx.createOscillator();
        const gain = sounds.ctx.createGain();
        osc.type = 'square';
        osc.frequency.setValueAtTime(800, sounds.ctx.currentTime);
        osc.frequency.exponentialRampToValueAtTime(400, sounds.ctx.currentTime + 0.1);
        gain.gain.setValueAtTime(0.1, sounds.ctx.currentTime);
        gain.gain.exponentialRampToValueAtTime(0.001, sounds.ctx.currentTime + 0.1);
        osc.connect(gain);
        gain.connect(sounds.ctx.destination);
        osc.start();
        osc.stop(sounds.ctx.currentTime + 0.1);
    };
}

function createNotificationSound() {
    if (!sounds.ctx) return null;
    return () => {
        const osc = sounds.ctx.createOscillator();
        const gain = sounds.ctx.createGain();
        osc.type = 'sine';
        osc.frequency.setValueAtTime(523.25, sounds.ctx.currentTime); // C5
        osc.frequency.setValueAtTime(659.25, sounds.ctx.currentTime + 0.1); // E5
        osc.frequency.setValueAtTime(783.99, sounds.ctx.currentTime + 0.2); // G5
        gain.gain.setValueAtTime(0.08, sounds.ctx.currentTime);
        gain.gain.exponentialRampToValueAtTime(0.001, sounds.ctx.currentTime + 0.4);
        osc.connect(gain);
        gain.connect(sounds.ctx.destination);
        osc.start();
        osc.stop(sounds.ctx.currentTime + 0.4);
    };
}

function createBlockPlaceSound() {
    if (!sounds.ctx) return null;
    return () => {
        const osc = sounds.ctx.createOscillator();
        const gain = sounds.ctx.createGain();
        osc.type = 'triangle';
        osc.frequency.setValueAtTime(300, sounds.ctx.currentTime);
        osc.frequency.exponentialRampToValueAtTime(150, sounds.ctx.currentTime + 0.15);
        gain.gain.setValueAtTime(0.12, sounds.ctx.currentTime);
        gain.gain.exponentialRampToValueAtTime(0.001, sounds.ctx.currentTime + 0.15);
        osc.connect(gain);
        gain.connect(sounds.ctx.destination);
        osc.start();
        osc.stop(sounds.ctx.currentTime + 0.15);
    };
}

function createBlockBreakSound() {
    if (!sounds.ctx) return null;
    return () => {
        const osc = sounds.ctx.createOscillator();
        const gain = sounds.ctx.createGain();
        osc.type = 'sawtooth';
        osc.frequency.setValueAtTime(200, sounds.ctx.currentTime);
        osc.frequency.exponentialRampToValueAtTime(50, sounds.ctx.currentTime + 0.2);
        gain.gain.setValueAtTime(0.1, sounds.ctx.currentTime);
        gain.gain.exponentialRampToValueAtTime(0.001, sounds.ctx.currentTime + 0.2);
        osc.connect(gain);
        gain.connect(sounds.ctx.destination);
        osc.start();
        osc.stop(sounds.ctx.currentTime + 0.2);
    };
}

function playSound(soundName) {
    if (sounds[soundName] && typeof sounds[soundName] === 'function') {
        try {
            sounds[soundName]();
        } catch (e) {
            console.warn('Sound playback failed:', e);
        }
    }
}

// ============================================================
// Event Listeners
// ============================================================

function setupEventListeners() {
    // Form submission
    loginForm.addEventListener('submit', handleLogin);
    loginButton.addEventListener('click', handleLogin);

    // Power button
    powerButton.addEventListener('click', handlePower);

    // Accessibility button
    a11yButton.addEventListener('click', toggleHighContrast);

    // Input focus/blur for sounds
    passwordInput.addEventListener('focus', () => playSound('click'));
    sessionSelector.addEventListener('focus', () => playSound('click'));
    languageSelector.addEventListener('focus', () => playSound('click'));
    powerButton.addEventListener('focus', () => playSound('click'));
    a11yButton.addEventListener('focus', () => playSound('click'));

    // Button clicks
    loginButton.addEventListener('mousedown', () => playSound('blockPlace'));
    powerButton.addEventListener('mousedown', () => playSound('blockBreak'));
    a11yButton.addEventListener('mousedown', () => playSound('click'));

    // Keyboard navigation
    document.addEventListener('keydown', handleKeydown);

    // Password input - show notification on first keystroke
    let firstKeystroke = true;
    passwordInput.addEventListener('input', () => {
        if (firstKeystroke) {
            playSound('notification');
            firstKeystroke = false;
        }
    });

    // Session/language change
    sessionSelector.addEventListener('change', () => playSound('click'));
    languageSelector.addEventListener('change', () => playSound('notification'));
}

function handleKeydown(e) {
    // Enter to login
    if (e.key === 'Enter' && document.activeElement !== powerButton && document.activeElement !== a11yButton) {
        e.preventDefault();
        handleLogin(e);
    }

    // Escape to clear password
    if (e.key === 'Escape') {
        passwordInput.value = '';
        passwordInput.focus();
        playSound('blockBreak');
    }

    // Tab navigation sound
    if (e.key === 'Tab') {
        playSound('click');
    }
}

function handleLogin(e) {
    e.preventDefault();
    const password = passwordInput.value;

    if (!password) {
        shakeForm();
        playSound('blockBreak');
        return;
    }

    playSound('blockPlace');

    // Disable form during authentication
    loginButton.disabled = true;
    loginButton.textContent = 'Prüfe...';
    passwordInput.disabled = true;

    // Call LightDM authentication via greeter API
    if (typeof lightdm !== 'undefined') {
        lightdm.provide_secret(password);
    } else {
        // Fallback for testing
        console.log('Login attempt with password:', password);
        setTimeout(() => {
            loginButton.disabled = false;
            loginButton.textContent = 'Anmelden';
            passwordInput.disabled = false;
            passwordInput.focus();
        }, 1000);
    }
}

function handlePower() {
    playSound('blockBreak');
    if (typeof lightdm !== 'undefined') {
        lightdm.shutdown();
    }
}

function toggleHighContrast() {
    highContrast = !highContrast;
    document.body.classList.toggle('high-contrast', highContrast);
    localStorage.setItem('highContrast', highContrast);
    playSound(highContrast ? 'notification' : 'click');
    a11yButton.textContent = highContrast
        ? 'Barrierefreiheit: Kontrast AUS'
        : 'Barrierefreiheit: Kontrast ein/aus';
}

// ============================================================
// LightDM Callbacks (called by LightDM)
// ============================================================

function show_prompt(text) {
    // Called when LightDM asks for password
    if (greeting) {
        greeting.innerHTML = `Willkommen zurück,<br><span class="username">${text}</span>!`;
    }
    usernameEl.textContent = text;
    passwordInput.value = '';
    passwordInput.focus();
    loginButton.disabled = false;
    loginButton.textContent = 'Anmelden';
    passwordInput.disabled = false;
}

function show_error(text) {
    // Called when authentication fails
    shakeForm();
    playSound('blockBreak');
    // Could show error message here
    console.error('Auth error:', text);
}

function authentication_complete() {
    // Called when authentication succeeds
    playSound('notification');
    loginButton.textContent = 'Lädt...';
    // LightDM will start the session
}

function show_message(text) {
    // Called for info messages
    console.log('LightDM message:', text);
}

// ============================================================
// Visual Effects
// ============================================================

function shakeForm() {
    const container = document.getElementById('loginContainer');
    container.style.animation = 'none';
    container.offsetHeight; // Trigger reflow
    container.style.animation = 'shake 0.4s ease-in-out';
    setTimeout(() => {
        container.style.animation = '';
    }, 400);
}

// Add shake animation dynamically
const shakeStyle = document.createElement('style');
shakeStyle.textContent = `
    @keyframes shake {
        0%, 100% { transform: translateX(0); }
        10%, 30%, 50%, 70%, 90% { transform: translateX(-4px); }
        20%, 40%, 60%, 80% { transform: translateX(4px); }
    }
`;
document.head.appendChild(shakeStyle);

function createParticles() {
    const bg = document.getElementById('background');
    const particleCount = 30;
    const blockTypes = ['grass', 'dirt', 'stone', 'ore-redstone', 'ore-diamond', 'ore-gold'];

    for (let i = 0; i < particleCount; i++) {
        const particle = document.createElement('div');
        const type = blockTypes[Math.floor(Math.random() * blockTypes.length)];
        particle.className = `block-particle ${type}`;

        // Random position
        particle.style.left = Math.random() * 100 + '%';
        particle.style.top = Math.random() * 100 + '%';

        // Random size (16-32px)
        const size = 16 + Math.random() * 16;
        particle.style.width = size + 'px';
        particle.style.height = size + 'px';

        // Random animation
        const duration = 20 + Math.random() * 40;
        const delay = Math.random() * 20;
        particle.style.animation = `float ${duration}s ${delay}s infinite ease-in-out`;

        bg.appendChild(particle);
        particles.push(particle);
    }

    // Add float animation
    const floatStyle = document.createElement('style');
    floatStyle.textContent = `
        @keyframes float {
            0%, 100% { transform: translateY(0) rotate(0deg); opacity: 0.1; }
            25% { transform: translateY(-30px) rotate(90deg); opacity: 0.3; }
            50% { transform: translateY(0) rotate(180deg); opacity: 0.15; }
            75% { transform: translateY(20px) rotate(270deg); opacity: 0.25; }
        }
    `;
    document.head.appendChild(floatStyle);
}

function updateGreeting() {
    const hour = new Date().getHours();
    let greetingText = 'Willkommen zurück';

    if (hour < 6) greetingText = 'Gute Nacht';
    else if (hour < 10) greetingText = 'Guten Morgen';
    else if (hour < 14) greetingText = 'Guten Tag';
    else if (hour < 18) greetingText = 'Guten Nachmittag';
    else if (hour < 22) greetingText = 'Guten Abend';
    else greetingText = 'Gute Nacht';

    if (greeting) {
        greeting.innerHTML = `${greetingText},<br><span class="username">${usernameEl.textContent || 'Kid'}</span>!`;
    }
}

// ============================================================
// Expose for LightDM
// ============================================================

window.show_prompt = show_prompt;
window.show_error = show_error;
window.authentication_complete = authentication_complete;
window.show_message = show_message;