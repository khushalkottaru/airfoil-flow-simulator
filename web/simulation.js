/**
 * Simulation controller with particle animation system
 */

import { generateCoords } from './geometry.js';
import { definePanels } from './physics.js';
import { solvePanels, calculateFlowField, computeLiftCoefficient } from './solver.js';

export class Simulation {
    constructor(canvas) {
        this.canvas = canvas;
        this.ctx = canvas.getContext('2d');
        
        // Simulation parameters
        this.params = {
            nacaCamber: 2,
            nacaCamberPos: 4,
            nacaThickness: 12,
            angleOfAttack: 5,
            freestreamVelocity: 10,
            numPanels: 80,
            chord: 1.0
        };
        
        // Derived state
        this.panels = [];
        this.xUpper = null;
        this.yUpper = null;
        this.xLower = null;
        this.yLower = null;
        this.Cl = 0;
        
        // Particle system
        this.particles = [];
        this.numParticles = 600;
        
        // View settings
        this.scale = 200;
        this.offsetX = 0;
        this.offsetY = 0;
        
        // Animation
        this.animationId = null;
        this.lastTime = 0;
        this.timeScale = 1.0;
        
        // Initialize
        this.resize();
        this.solve();
        this.initParticles();
    }
    
    getNacaNumber() {
        const c = this.params.nacaCamber;
        const p = this.params.nacaCamberPos;
        const t = this.params.nacaThickness.toString().padStart(2, '0');
        return `${c}${p}${t}`;
    }
    
    resize() {
        const dpr = window.devicePixelRatio || 1;
        const rect = this.canvas.getBoundingClientRect();
        this.canvas.width = rect.width * dpr;
        this.canvas.height = rect.height * dpr;
        this.ctx.scale(dpr, dpr);
        
        // Update scale to fit airfoil nicely
        this.scale = Math.min(rect.width, rect.height) * 0.35;
        this.offsetX = rect.width * 0.4;
        this.offsetY = rect.height * 0.5;
    }
    
    solve() {
        try {
            const nacaNumber = this.getNacaNumber();
            const { xUpper, yUpper, xLower, yLower } = generateCoords(
                nacaNumber, 
                this.params.numPanels, 
                this.params.chord
            );
            
            this.xUpper = xUpper;
            this.yUpper = yUpper;
            this.xLower = xLower;
            this.yLower = yLower;
            
            this.panels = definePanels(xUpper, yUpper, xLower, yLower);
            solvePanels(this.panels, this.params.freestreamVelocity, this.params.angleOfAttack);
            
            const result = computeLiftCoefficient(
                this.panels, 
                this.params.freestreamVelocity, 
                this.params.chord
            );
            this.Cl = result.Cl;
        } catch (e) {
            console.error('Solver error:', e);
        }
    }
    
    initParticles() {
        this.particles = [];
        const width = this.canvas.width / (window.devicePixelRatio || 1);
        const height = this.canvas.height / (window.devicePixelRatio || 1);
        
        for (let i = 0; i < this.numParticles; i++) {
            this.particles.push(this.createParticle(true));
        }
    }
    
    createParticle(randomX = false) {
        const width = this.canvas.width / (window.devicePixelRatio || 1);
        const height = this.canvas.height / (window.devicePixelRatio || 1);
        
        // Spawn from left side with some randomness
        const x = randomX ? 
            (Math.random() * width) : 
            (-10 + Math.random() * 30);
        
        // Vertical distribution focused around the airfoil
        const y = height * 0.15 + Math.random() * height * 0.7;
        
        return {
            x,
            y,
            vx: this.params.freestreamVelocity * 5,
            vy: 0,
            age: 0,
            maxAge: 200 + Math.random() * 200,
            trail: [],
            maxTrail: 8 + Math.floor(Math.random() * 8)
        };
    }
    
    worldToScreen(wx, wy) {
        // Apply angle of attack rotation
        const aoa = -this.params.angleOfAttack * Math.PI / 180;
        const rx = wx * Math.cos(aoa) - wy * Math.sin(aoa);
        const ry = wx * Math.sin(aoa) + wy * Math.cos(aoa);
        
        return {
            x: this.offsetX + rx * this.scale,
            y: this.offsetY - ry * this.scale
        };
    }
    
    screenToWorld(sx, sy) {
        const wx = (sx - this.offsetX) / this.scale;
        const wy = -(sy - this.offsetY) / this.scale;
        
        // Reverse angle of attack rotation
        const aoa = this.params.angleOfAttack * Math.PI / 180;
        return {
            x: wx * Math.cos(aoa) - wy * Math.sin(aoa),
            y: wx * Math.sin(aoa) + wy * Math.cos(aoa)
        };
    }
    
    isInsideAirfoil(wx, wy) {
        // Quick bounding box check
        if (wx < -0.05 || wx > this.params.chord + 0.05) return false;
        if (Math.abs(wy) > 0.15) return false;
        
        // More precise check using ray casting
        let inside = false;
        const n = this.xUpper.length;
        
        // Check upper surface
        for (let i = 0; i < n - 1; i++) {
            const x1 = this.xUpper[i], y1 = this.yUpper[i];
            const x2 = this.xUpper[i + 1], y2 = this.yUpper[i + 1];
            
            if ((y1 > wy) !== (y2 > wy)) {
                const xInt = (x2 - x1) * (wy - y1) / (y2 - y1) + x1;
                if (wx < xInt) inside = !inside;
            }
        }
        
        // Check lower surface (reversed)
        for (let i = 0; i < n - 1; i++) {
            const x1 = this.xLower[n - 1 - i], y1 = this.yLower[n - 1 - i];
            const x2 = this.xLower[n - 2 - i], y2 = this.yLower[n - 2 - i];
            
            if ((y1 > wy) !== (y2 > wy)) {
                const xInt = (x2 - x1) * (wy - y1) / (y2 - y1) + x1;
                if (wx < xInt) inside = !inside;
            }
        }
        
        return inside;
    }
    
    updateParticles(dt) {
        const width = this.canvas.width / (window.devicePixelRatio || 1);
        const height = this.canvas.height / (window.devicePixelRatio || 1);
        
        // Batch calculate velocities for all particles
        const xPoints = new Float64Array(this.particles.length);
        const yPoints = new Float64Array(this.particles.length);
        
        for (let i = 0; i < this.particles.length; i++) {
            const world = this.screenToWorld(this.particles[i].x, this.particles[i].y);
            xPoints[i] = world.x;
            yPoints[i] = world.y;
        }
        
        const { u, v } = calculateFlowField(
            this.panels,
            this.params.freestreamVelocity,
            this.params.angleOfAttack,
            xPoints,
            yPoints
        );
        
        // Update particles
        const speedScale = 15 * this.timeScale;
        
        for (let i = 0; i < this.particles.length; i++) {
            const p = this.particles[i];
            const world = { x: xPoints[i], y: yPoints[i] };
            
            // Check if inside airfoil
            if (this.isInsideAirfoil(world.x, world.y)) {
                this.particles[i] = this.createParticle(false);
                continue;
            }
            
            // Save trail
            p.trail.push({ x: p.x, y: p.y });
            if (p.trail.length > p.maxTrail) {
                p.trail.shift();
            }
            
            // Velocity in world coordinates
            const vx = u[i] * speedScale;
            const vy = v[i] * speedScale;
            
            // Convert back to screen movement (accounting for AOA)
            const aoa = -this.params.angleOfAttack * Math.PI / 180;
            p.vx = vx * Math.cos(aoa) + vy * Math.sin(aoa);
            p.vy = -(-vx * Math.sin(aoa) + vy * Math.cos(aoa));
            
            // Update position
            p.x += p.vx * dt;
            p.y += p.vy * dt;
            p.age++;
            
            // Recycle if out of bounds or too old
            if (p.x > width + 50 || p.x < -100 || 
                p.y < -50 || p.y > height + 50 || 
                p.age > p.maxAge) {
                this.particles[i] = this.createParticle(false);
            }
        }
    }
    
    draw() {
        const ctx = this.ctx;
        const width = this.canvas.width / (window.devicePixelRatio || 1);
        const height = this.canvas.height / (window.devicePixelRatio || 1);
        
        // Clear with gradient background
        const gradient = ctx.createLinearGradient(0, 0, 0, height);
        gradient.addColorStop(0, '#0a0a1a');
        gradient.addColorStop(1, '#1a1a2e');
        ctx.fillStyle = gradient;
        ctx.fillRect(0, 0, width, height);
        
        // Draw particles with trails
        this.drawParticles();
        
        // Draw airfoil
        this.drawAirfoil();
    }
    
    drawParticles() {
        const ctx = this.ctx;
        
        for (const p of this.particles) {
            // Calculate speed for color
            const speed = Math.sqrt(p.vx * p.vx + p.vy * p.vy);
            const normalizedSpeed = Math.min(speed / (this.params.freestreamVelocity * 30), 1.5);
            
            // Color based on speed: slow = cyan, fast = magenta
            const hue = 200 - normalizedSpeed * 120; // 200 (cyan) to 80 (yellow-green) to 320 (magenta)
            const saturation = 80 + normalizedSpeed * 20;
            const lightness = 50 + normalizedSpeed * 20;
            
            // Draw trail
            if (p.trail.length > 1) {
                ctx.beginPath();
                ctx.moveTo(p.trail[0].x, p.trail[0].y);
                
                for (let i = 1; i < p.trail.length; i++) {
                    ctx.lineTo(p.trail[i].x, p.trail[i].y);
                }
                ctx.lineTo(p.x, p.y);
                
                const alpha = 0.3 + normalizedSpeed * 0.3;
                ctx.strokeStyle = `hsla(${hue}, ${saturation}%, ${lightness}%, ${alpha})`;
                ctx.lineWidth = 1.5;
                ctx.stroke();
            }
            
            // Draw particle head
            ctx.beginPath();
            ctx.arc(p.x, p.y, 2.5, 0, Math.PI * 2);
            ctx.fillStyle = `hsl(${hue}, ${saturation}%, ${lightness}%)`;
            ctx.fill();
        }
    }
    
    drawAirfoil() {
        const ctx = this.ctx;
        
        if (!this.xUpper || !this.xLower) return;
        
        // Create airfoil path
        ctx.beginPath();
        
        // Upper surface
        let first = true;
        for (let i = 0; i < this.xUpper.length; i++) {
            const { x, y } = this.worldToScreen(this.xUpper[i], this.yUpper[i]);
            if (first) {
                ctx.moveTo(x, y);
                first = false;
            } else {
                ctx.lineTo(x, y);
            }
        }
        
        // Lower surface (reversed)
        for (let i = this.xLower.length - 1; i >= 0; i--) {
            const { x, y } = this.worldToScreen(this.xLower[i], this.yLower[i]);
            ctx.lineTo(x, y);
        }
        
        ctx.closePath();
        
        // Gradient fill
        const leadingEdge = this.worldToScreen(0, 0);
        const trailingEdge = this.worldToScreen(this.params.chord, 0);
        
        const airfoilGradient = ctx.createLinearGradient(
            leadingEdge.x, leadingEdge.y,
            trailingEdge.x, trailingEdge.y
        );
        airfoilGradient.addColorStop(0, '#2a2a4a');
        airfoilGradient.addColorStop(0.5, '#3a3a5a');
        airfoilGradient.addColorStop(1, '#2a2a4a');
        
        ctx.fillStyle = airfoilGradient;
        ctx.fill();
        
        // Outline with glow
        ctx.shadowColor = '#6366f1';
        ctx.shadowBlur = 15;
        ctx.strokeStyle = '#8b8bf5';
        ctx.lineWidth = 2;
        ctx.stroke();
        ctx.shadowBlur = 0;
    }
    
    drawInfo() {
        const ctx = this.ctx;
        const nacaNumber = this.getNacaNumber();
        
        // NACA label on airfoil
        const center = this.worldToScreen(this.params.chord * 0.5, 0);
        ctx.font = 'bold 16px Inter, system-ui, sans-serif';
        ctx.fillStyle = 'rgba(255, 255, 255, 0.8)';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText(`NACA ${nacaNumber}`, center.x, center.y);
    }
    
    animate(currentTime) {
        const dt = Math.min((currentTime - this.lastTime) / 1000, 0.05);
        this.lastTime = currentTime;
        
        this.updateParticles(dt);
        this.draw();
        
        this.animationId = requestAnimationFrame((t) => this.animate(t));
    }
    
    start() {
        if (this.animationId) return;
        this.lastTime = performance.now();
        this.animationId = requestAnimationFrame((t) => this.animate(t));
    }
    
    stop() {
        if (this.animationId) {
            cancelAnimationFrame(this.animationId);
            this.animationId = null;
        }
    }
    
    updateParam(name, value) {
        this.params[name] = value;
        this.solve();
    }
}
