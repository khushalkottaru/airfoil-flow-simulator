/**
 * Application entry point
 * Wires up UI controls to simulation
 */

import { Simulation } from './simulation.js';

// Initialize simulation
const canvas = document.getElementById('canvas');
const simulation = new Simulation(canvas);

// UI Elements
const elements = {
    nacaCamber: document.getElementById('nacaCamber'),
    nacaCamberPos: document.getElementById('nacaCamberPos'),
    nacaThickness: document.getElementById('nacaThickness'),
    angleOfAttack: document.getElementById('angleOfAttack'),
    velocity: document.getElementById('velocity'),
    chord: document.getElementById('chord'),
    animSpeed: document.getElementById('animSpeed'),
    nacaCamberVal: document.getElementById('nacaCamberVal'),
    nacaCamberPosVal: document.getElementById('nacaCamberPosVal'),
    nacaThicknessVal: document.getElementById('nacaThicknessVal'),
    angleOfAttackVal: document.getElementById('angleOfAttackVal'),
    velocityVal: document.getElementById('velocityVal'),
    chordVal: document.getElementById('chordVal'),
    animSpeedVal: document.getElementById('animSpeedVal'),
    clValue: document.getElementById('clValue'),
    nacaDisplay: document.getElementById('nacaDisplay')
};

// Debounce helper
function debounce(fn, delay) {
    let timeout;
    return (...args) => {
        clearTimeout(timeout);
        timeout = setTimeout(() => fn(...args), delay);
    };
}

// Update display values
function updateDisplays() {
    const camber = parseInt(elements.nacaCamber.value);
    const camberPos = parseInt(elements.nacaCamberPos.value);
    const thickness = parseInt(elements.nacaThickness.value);
    
    elements.nacaCamberVal.textContent = camber;
    elements.nacaCamberPosVal.textContent = camberPos;
    elements.nacaThicknessVal.textContent = thickness.toString().padStart(2, '0');
    elements.angleOfAttackVal.textContent = `${elements.angleOfAttack.value} deg`;
    elements.velocityVal.textContent = `${elements.velocity.value} m/s`;
    elements.chordVal.textContent = `${elements.chord.value} m`;
    elements.animSpeedVal.textContent = `${elements.animSpeed.value}x`;
    
    // Update NACA display
    const nacaNumber = `${camber}${camberPos}${thickness.toString().padStart(2, '0')}`;
    elements.nacaDisplay.textContent = `NACA ${nacaNumber}`;
    
    // Update Cl display
    elements.clValue.textContent = simulation.Cl.toFixed(4);
}

// Debounced solver update
const updateSolver = debounce(() => {
    simulation.solve();
    updateDisplays();
}, 50);

// Event listeners for sliders
elements.nacaCamber.addEventListener('input', () => {
    simulation.params.nacaCamber = parseInt(elements.nacaCamber.value);
    updateSolver();
    updateDisplays();
});

elements.nacaCamberPos.addEventListener('input', () => {
    simulation.params.nacaCamberPos = parseInt(elements.nacaCamberPos.value);
    updateSolver();
    updateDisplays();
});

elements.nacaThickness.addEventListener('input', () => {
    simulation.params.nacaThickness = parseInt(elements.nacaThickness.value);
    updateSolver();
    updateDisplays();
});

elements.angleOfAttack.addEventListener('input', () => {
    simulation.params.angleOfAttack = parseFloat(elements.angleOfAttack.value);
    updateSolver();
    updateDisplays();
});

elements.velocity.addEventListener('input', () => {
    simulation.params.freestreamVelocity = parseFloat(elements.velocity.value);
    updateSolver();
    updateDisplays();
});

elements.chord.addEventListener('input', () => {
    simulation.params.chord = parseFloat(elements.chord.value);
    updateSolver();
    updateDisplays();
});

elements.animSpeed.addEventListener('input', () => {
    simulation.timeScale = parseFloat(elements.animSpeed.value);
    updateDisplays();
});

// Handle window resize
window.addEventListener('resize', () => {
    simulation.resize();
    simulation.initParticles();
});

// Start simulation
updateDisplays();
simulation.start();

// Log startup
console.log('Airfoil Flow Simulator initialized');
