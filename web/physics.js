/**
 * Physics module for vortex panel method
 * Port of physics.py
 */

/**
 * Panel class representing a single line segment of the airfoil surface.
 */
export class Panel {
    constructor(xa, ya, xb, yb) {
        // Endpoints
        this.xa = xa;
        this.ya = ya;
        this.xb = xb;
        this.yb = yb;
        
        // Control Point (center of the panel)
        this.xc = (xa + xb) / 2;
        this.yc = (ya + yb) / 2;
        
        // Length of the panel
        this.length = Math.sqrt((xb - xa) ** 2 + (yb - ya) ** 2);
        
        // Orientation (Angle relative to X-axis)
        this.beta = Math.atan2(yb - ya, xb - xa);
        
        // Vortex Strength (to be solved)
        this.gamma = 0;
        
        // Coefficient of Pressure
        this.cp = 0;
    }
}

/**
 * Converts upper/lower coordinate arrays into a list of Panel objects.
 * @param {Float64Array} xu - Upper surface x coordinates
 * @param {Float64Array} yu - Upper surface y coordinates
 * @param {Float64Array} xl - Lower surface x coordinates
 * @param {Float64Array} yl - Lower surface y coordinates
 * @returns {Panel[]} Array of Panel objects
 */
export function definePanels(xu, yu, xl, yl) {
    // Stitch coordinates: Trailing Edge -> Bottom -> Leading Edge -> Top -> Trailing Edge
    // Flip the lower arrays so they go from TE to LE
    const n = xu.length;
    const m = xl.length;
    
    // Create stitched arrays
    const totalPoints = m + n - 1;
    const xEnds = new Float64Array(totalPoints);
    const yEnds = new Float64Array(totalPoints);
    
    // Add reversed lower surface
    for (let i = 0; i < m; i++) {
        xEnds[i] = xl[m - 1 - i];
        yEnds[i] = yl[m - 1 - i];
    }
    
    // Add upper surface (skip first point as it overlaps with last of lower)
    for (let i = 1; i < n; i++) {
        xEnds[m - 1 + i] = xu[i];
        yEnds[m - 1 + i] = yu[i];
    }
    
    // Create panels
    const panels = [];
    for (let i = 0; i < totalPoints - 1; i++) {
        panels.push(new Panel(xEnds[i], yEnds[i], xEnds[i + 1], yEnds[i + 1]));
    }
    
    return panels;
}

/**
 * Extract panel parameters as typed arrays for vectorized operations.
 * @param {Panel[]} panels 
 * @returns {Object} Panel parameters as Float64Arrays
 */
export function getPanelParams(panels) {
    const N = panels.length;
    const xa = new Float64Array(N);
    const ya = new Float64Array(N);
    const xb = new Float64Array(N);
    const yb = new Float64Array(N);
    const xc = new Float64Array(N);
    const yc = new Float64Array(N);
    const length = new Float64Array(N);
    const beta = new Float64Array(N);
    const gamma = new Float64Array(N);
    
    for (let i = 0; i < N; i++) {
        xa[i] = panels[i].xa;
        ya[i] = panels[i].ya;
        xb[i] = panels[i].xb;
        yb[i] = panels[i].yb;
        xc[i] = panels[i].xc;
        yc[i] = panels[i].yc;
        length[i] = panels[i].length;
        beta[i] = panels[i].beta;
        gamma[i] = panels[i].gamma;
    }
    
    return { xa, ya, xb, yb, xc, yc, length, beta, gamma };
}
