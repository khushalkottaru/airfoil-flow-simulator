/**
 * Solver module for vortex panel method
 * Port of solver.py
 */

import { getPanelParams } from './physics.js';

/**
 * Compute geometric influence of panels on target points.
 * @param {Float64Array} xTargets - Target X coordinates
 * @param {Float64Array} yTargets - Target Y coordinates  
 * @param {Float64Array} panelXa - Panel start X
 * @param {Float64Array} panelYa - Panel start Y
 * @param {Float64Array} panelLength - Panel lengths
 * @param {Float64Array} panelBeta - Panel angles
 * @returns {Object} {uLoc, wLoc} - 2D arrays of induced velocities in local frame
 */
function computeGeometricIntegral(xTargets, yTargets, panelXa, panelYa, panelLength, panelBeta) {
    const M = xTargets.length;
    const N = panelXa.length;
    
    // Result arrays: M targets x N panels
    const uLoc = new Float64Array(M * N);
    const wLoc = new Float64Array(M * N);
    
    const twoPi = 2 * Math.PI;
    
    for (let i = 0; i < M; i++) {
        const xt = xTargets[i];
        const yt = yTargets[i];
        
        for (let j = 0; j < N; j++) {
            const xp = panelXa[j];
            const yp = panelYa[j];
            const pl = panelLength[j];
            const pb = panelBeta[j];
            
            // Translate
            const dx = xt - xp;
            const dy = yt - yp;
            
            // Rotate to local coordinates
            const cp = Math.cos(pb);
            const sp = Math.sin(pb);
            
            const xLocal = dx * cp + dy * sp;
            const yLocal = -dx * sp + dy * cp;
            
            // Distances
            const r1Sq = xLocal * xLocal + yLocal * yLocal + 1e-12;
            const r2Sq = (xLocal - pl) * (xLocal - pl) + yLocal * yLocal + 1e-12;
            
            // Angles
            const theta1 = Math.atan2(yLocal, xLocal);
            const theta2 = Math.atan2(yLocal, xLocal - pl);
            
            // Vortex sheet integrals
            const idx = i * N + j;
            uLoc[idx] = -(theta2 - theta1) / twoPi;
            wLoc[idx] = 0.5 * Math.log(r2Sq / r1Sq) / twoPi;
        }
    }
    
    return { uLoc, wLoc, M, N };
}

/**
 * Solve system of linear equations Ax = b using Gaussian elimination with partial pivoting.
 * @param {Float64Array} A - Matrix as flat array (N x N)
 * @param {Float64Array} b - Right-hand side vector
 * @param {number} N - Size of the system
 * @returns {Float64Array} Solution vector x
 */
export function solveSystem(A, b, N) {
    // Create copies to avoid modifying originals
    const a = new Float64Array(A);
    const x = new Float64Array(b);
    
    // Forward elimination with partial pivoting
    for (let k = 0; k < N - 1; k++) {
        // Find pivot
        let maxVal = Math.abs(a[k * N + k]);
        let maxRow = k;
        for (let i = k + 1; i < N; i++) {
            const val = Math.abs(a[i * N + k]);
            if (val > maxVal) {
                maxVal = val;
                maxRow = i;
            }
        }
        
        // Swap rows if needed
        if (maxRow !== k) {
            for (let j = k; j < N; j++) {
                const temp = a[k * N + j];
                a[k * N + j] = a[maxRow * N + j];
                a[maxRow * N + j] = temp;
            }
            const temp = x[k];
            x[k] = x[maxRow];
            x[maxRow] = temp;
        }
        
        // Eliminate
        for (let i = k + 1; i < N; i++) {
            const factor = a[i * N + k] / a[k * N + k];
            for (let j = k; j < N; j++) {
                a[i * N + j] -= factor * a[k * N + j];
            }
            x[i] -= factor * x[k];
        }
    }
    
    // Back substitution
    for (let i = N - 1; i >= 0; i--) {
        let sum = x[i];
        for (let j = i + 1; j < N; j++) {
            sum -= a[i * N + j] * x[j];
        }
        x[i] = sum / a[i * N + i];
    }
    
    return x;
}

/**
 * Build the influence matrix and RHS for the vortex panel method.
 * @param {Panel[]} panels 
 * @param {number} freestreamVelocity 
 * @param {number} angleOfAttack - In degrees
 * @returns {Object} {matrix, rhs, N}
 */
export function buildInfluenceMatrix(panels, freestreamVelocity, angleOfAttack) {
    const N = panels.length;
    const params = getPanelParams(panels);
    const { xa, ya, xc, yc, length, beta } = params;
    
    // Compute geometric integrals
    const { uLoc, wLoc } = computeGeometricIntegral(xc, yc, xa, ya, length, beta);
    
    // Build influence matrix
    const matrix = new Float64Array(N * N);
    
    for (let i = 0; i < N; i++) {
        const betaI = beta[i];
        const cpI = Math.cos(betaI);
        const spI = Math.sin(betaI);
        
        for (let j = 0; j < N; j++) {
            const idx = i * N + j;
            const betaJ = beta[j];
            const cpJ = Math.cos(betaJ);
            const spJ = Math.sin(betaJ);
            
            // Rotate to global
            const uGlobal = uLoc[idx] * cpJ - wLoc[idx] * spJ;
            const vGlobal = uLoc[idx] * spJ + wLoc[idx] * cpJ;
            
            // Project onto normal of target panel
            // Normal: (-sin(beta), cos(beta))
            matrix[idx] = -uGlobal * spI + vGlobal * cpI;
        }
        
        // Fix diagonal (self-induced normal velocity = 0)
        matrix[i * N + i] = 0.0;
    }
    
    // Build RHS vector
    const alphaRad = angleOfAttack * Math.PI / 180;
    const Uinf = freestreamVelocity * Math.cos(alphaRad);
    const Winf = freestreamVelocity * Math.sin(alphaRad);
    
    const rhs = new Float64Array(N);
    for (let i = 0; i < N; i++) {
        const nx = -Math.sin(beta[i]);
        const ny = Math.cos(beta[i]);
        rhs[i] = -(Uinf * nx + Winf * ny);
    }
    
    // Kutta condition: gamma_0 + gamma_{N-1} = 0
    for (let j = 0; j < N; j++) {
        matrix[(N - 1) * N + j] = 0.0;
    }
    matrix[(N - 1) * N + 0] = 1.0;
    matrix[(N - 1) * N + (N - 1)] = 1.0;
    rhs[N - 1] = 0.0;
    
    return { matrix, rhs, N };
}

/**
 * Calculate velocity at arbitrary points in the flow field.
 * @param {Panel[]} panels 
 * @param {number} freestreamVelocity 
 * @param {number} angleOfAttack - In degrees
 * @param {Float64Array} xPoints 
 * @param {Float64Array} yPoints 
 * @returns {Object} {u, v} - Velocity components at each point
 */
export function calculateFlowField(panels, freestreamVelocity, angleOfAttack, xPoints, yPoints) {
    const M = xPoints.length;
    const N = panels.length;
    const params = getPanelParams(panels);
    const { xa, ya, length, beta, gamma } = params;
    
    // Compute geometric integrals
    const { uLoc, wLoc } = computeGeometricIntegral(xPoints, yPoints, xa, ya, length, beta);
    
    // Compute induced velocities
    const u = new Float64Array(M);
    const v = new Float64Array(M);
    
    for (let i = 0; i < M; i++) {
        let uSum = 0;
        let vSum = 0;
        
        for (let j = 0; j < N; j++) {
            const idx = i * N + j;
            const betaJ = beta[j];
            const cpJ = Math.cos(betaJ);
            const spJ = Math.sin(betaJ);
            const g = gamma[j];
            
            // Rotate to global and weight by gamma
            uSum += (uLoc[idx] * cpJ - wLoc[idx] * spJ) * g;
            vSum += (uLoc[idx] * spJ + wLoc[idx] * cpJ) * g;
        }
        
        u[i] = uSum;
        v[i] = vSum;
    }
    
    // Add freestream
    const alphaRad = angleOfAttack * Math.PI / 180;
    const Uinf = freestreamVelocity * Math.cos(alphaRad);
    const Vinf = freestreamVelocity * Math.sin(alphaRad);
    
    for (let i = 0; i < M; i++) {
        u[i] += Uinf;
        v[i] += Vinf;
    }
    
    return { u, v };
}

/**
 * Compute lift coefficient from panel solution.
 * @param {Panel[]} panels 
 * @param {number} Vinf 
 * @param {number} chord 
 * @returns {Object} {Cl, Gamma}
 */
export function computeLiftCoefficient(panels, Vinf, chord) {
    // Total circulation: sum(gamma * panel_length)
    let Gamma = 0;
    for (const p of panels) {
        Gamma -= p.gamma * p.length;
    }
    
    // Lift coefficient using Kutta-Joukowski
    const rho = 1.225;
    const Lprime = rho * Vinf * Gamma;
    let Cl = 0;
    
    if (chord > 0 && Vinf > 0) {
        Cl = Lprime / (0.5 * rho * Vinf * Vinf * chord);
        // Correction factor for panel method
        Cl = Cl / (2 * Math.PI);
    }
    
    return { Cl, Gamma };
}

/**
 * Run the complete flow solver.
 * @param {Panel[]} panels 
 * @param {number} freestreamVelocity 
 * @param {number} angleOfAttack 
 * @returns {Panel[]} Panels with solved gamma values
 */
export function solvePanels(panels, freestreamVelocity, angleOfAttack) {
    const { matrix, rhs, N } = buildInfluenceMatrix(panels, freestreamVelocity, angleOfAttack);
    const gamma = solveSystem(matrix, rhs, N);
    
    // Update panels
    for (let i = 0; i < N; i++) {
        panels[i].gamma = gamma[i];
    }
    
    return panels;
}
