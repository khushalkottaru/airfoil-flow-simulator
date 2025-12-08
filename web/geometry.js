/**
 * Geometry module for NACA 4-digit airfoil generation
 * Port of geometry.py
 */

/**
 * Parses the 4-digit NACA number to extract airfoil parameters.
 * @param {string} nacaNumber - The 4-digit NACA number (e.g. '2412')
 * @returns {Object} - {maxCamber, locationMaxCamber, maxThickness}
 */
export function getNacaParams(nacaNumber) {
    const nacaStr = String(nacaNumber).padStart(4, '0');
    
    if (nacaStr.length !== 4 || !/^\d{4}$/.test(nacaStr)) {
        throw new Error('NACA number must be a 4-digit integer.');
    }
    
    // M: Maximum camber (1st digit)
    // P: Location of maximum camber (2nd digit)
    // XX: Maximum thickness (3rd and 4th digits)
    const maxCamber = parseInt(nacaStr[0]) / 100.0;
    const locationMaxCamber = parseInt(nacaStr[1]) / 10.0;
    const maxThickness = parseInt(nacaStr.slice(2)) / 100.0;
    
    return { maxCamber, locationMaxCamber, maxThickness };
}

/**
 * Generates the upper and lower surface coordinates for a NACA 4-digit airfoil.
 * @param {string} nacaNumber - The 4-digit NACA number
 * @param {number} numPoints - Number of points to generate
 * @param {number} chord - Chord length
 * @returns {Object} - {xUpper, yUpper, xLower, yLower} as Float64Arrays
 */
export function generateCoords(nacaNumber, numPoints = 100, chord = 1.0) {
    const { maxCamber, locationMaxCamber, maxThickness } = getNacaParams(nacaNumber);
    
    // Setup the Grid (Cosine Spacing for higher density at LE and TE)
    const xUpper = new Float64Array(numPoints);
    const yUpper = new Float64Array(numPoints);
    const xLower = new Float64Array(numPoints);
    const yLower = new Float64Array(numPoints);
    
    // Thickness distribution coefficients
    const a0 = 0.2969;
    const a1 = -0.1260;
    const a2 = -0.3516;
    const a3 = 0.2843;
    const a4 = -0.1015;
    
    for (let i = 0; i < numPoints; i++) {
        // Cosine spacing
        const beta = (i / (numPoints - 1)) * Math.PI;
        const x = (1 - Math.cos(beta)) / 2 * chord;
        const xi = x / chord; // Normalized x-coordinate
        
        // Thickness formula
        const yt = 5 * maxThickness * chord * (
            a0 * Math.sqrt(xi) +
            a1 * xi +
            a2 * xi * xi +
            a3 * xi * xi * xi +
            a4 * xi * xi * xi * xi
        );
        
        // Symmetric airfoil case
        if (locationMaxCamber === 0) {
            xUpper[i] = x;
            yUpper[i] = yt;
            xLower[i] = x;
            yLower[i] = -yt;
            continue;
        }
        
        // Cambered airfoil
        const m = maxCamber;
        const p = locationMaxCamber;
        
        let yc, dyc;
        if (xi <= p) {
            // Forward of max camber location
            yc = (m / (p * p)) * (2 * p * xi - xi * xi) * chord;
            dyc = (2 * m / (p * p)) * (p - xi);
        } else {
            // Aft of max camber location
            yc = (m / ((1 - p) * (1 - p))) * ((1 - 2 * p) + 2 * p * xi - xi * xi) * chord;
            dyc = (2 * m / ((1 - p) * (1 - p))) * (p - xi);
        }
        
        const theta = Math.atan(dyc);
        
        xUpper[i] = x - yt * Math.sin(theta);
        yUpper[i] = yc + yt * Math.cos(theta);
        xLower[i] = x + yt * Math.sin(theta);
        yLower[i] = yc - yt * Math.cos(theta);
    }
    
    return { xUpper, yUpper, xLower, yLower };
}
