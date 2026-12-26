import React, { useEffect, useRef } from "react";

/**
 * WaveMeshCanvas — High-performance 3D Dot-Matrix & Wireframe Wave Mesh
 * - Sweeping Quantum Violet wave on the left
 * - Sweeping Neural Cyan wave on the right
 * - Deep Obsidian space background (#05050A)
 * - Pure Canvas 2D math with 3D perspective projection and low CPU footprint
 */
export default function WaveMeshCanvas({ className = "" }) {
  const canvasRef = useRef(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d", { alpha: false });
    if (!ctx) return;

    let animationFrameId;
    let width = 0;
    let height = 0;
    let time = 0;

    const handleResize = () => {
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      width = canvas.parentElement ? canvas.parentElement.clientWidth : window.innerWidth;
      height = canvas.parentElement ? canvas.parentElement.clientHeight : window.innerHeight;
      canvas.width = width * dpr;
      canvas.height = height * dpr;
      ctx.scale(dpr, dpr);
    };

    handleResize();
    window.addEventListener("resize", handleResize);

    const cols = 38;
    const rows = 24;

    const render = () => {
      time += 0.012;
      // Deep Obsidian base fill
      ctx.fillStyle = "#05050A";
      ctx.fillRect(0, 0, width, height);

      // Ambient background glow gradients
      const violetGlow = ctx.createRadialGradient(
        width * 0.18, height * 0.45, 10,
        width * 0.18, height * 0.45, Math.max(width * 0.4, 300)
      );
      violetGlow.addColorStop(0, "rgba(139, 92, 246, 0.14)");
      violetGlow.addColorStop(0.6, "rgba(139, 92, 246, 0.03)");
      violetGlow.addColorStop(1, "rgba(5, 5, 10, 0)");
      ctx.fillStyle = violetGlow;
      ctx.fillRect(0, 0, width, height);

      const cyanGlow = ctx.createRadialGradient(
        width * 0.82, height * 0.55, 10,
        width * 0.82, height * 0.55, Math.max(width * 0.4, 300)
      );
      cyanGlow.addColorStop(0, "rgba(34, 211, 238, 0.12)");
      cyanGlow.addColorStop(0.6, "rgba(34, 211, 238, 0.02)");
      cyanGlow.addColorStop(1, "rgba(5, 5, 10, 0)");
      ctx.fillStyle = cyanGlow;
      ctx.fillRect(0, 0, width, height);

      // 3D Perspective Wave Grid
      const fov = 340;
      const originX = width * 0.5;
      const originY = height * 0.72;
      const spacingX = width * 1.5 / cols;
      const spacingZ = 28;

      ctx.lineWidth = 1;

      for (let r = 0; r < rows; r++) {
        const z = (rows - r) * spacingZ;
        const scale = fov / (fov + z);
        const yOffset = (r * 18 - 80) * scale;

        for (let c = 0; c < cols; c++) {
          const xWorld = (c - cols / 2) * spacingX;
          const distNorm = c / cols; // 0 (left) to 1 (right)

          // Undulating wave harmonics
          const waveLeft = Math.sin(time + c * 0.18 + r * 0.22) * 38 * Math.cos(time * 0.7 + c * 0.08);
          const waveRight = Math.cos(time * 0.85 + c * 0.2 - r * 0.18) * 34 * Math.sin(time * 0.5 + r * 0.12);
          
          // Blend left violet harmonic into right cyan harmonic
          const elevation = (waveLeft * (1 - distNorm) + waveRight * distNorm) * scale;

          const screenX = originX + xWorld * scale;
          const screenY = originY + yOffset - elevation;

          if (screenX < -20 || screenX > width + 20 || screenY < -20 || screenY > height + 20) {
            continue;
          }

          // Left side is Quantum Violet (#8B5CF6), Right side is Neural Cyan (#22D3EE)
          const rCol = Math.round(139 * (1 - distNorm) + 34 * distNorm);
          const gCol = Math.round(92 * (1 - distNorm) + 211 * distNorm);
          const bCol = Math.round(246 * (1 - distNorm) + 238 * distNorm);
          const baseAlpha = (0.2 + (1 - r / rows) * 0.55) * Math.min(scale * 1.4, 1);

          // Dot matrix node
          const dotRadius = Math.max(0.8, (2.6 * scale));
          ctx.beginPath();
          ctx.arc(screenX, screenY, dotRadius, 0, Math.PI * 2);
          ctx.fillStyle = `rgba(${rCol}, ${gCol}, ${bCol}, ${baseAlpha.toFixed(3)})`;
          ctx.fill();

          // Delicate connecting wireframe segments to next horizontal node
          if (c < cols - 1 && r % 2 === 0) {
            const nextXWorld = (c + 1 - cols / 2) * spacingX;
            const nextDistNorm = (c + 1) / cols;
            const nextElevation = (
              Math.sin(time + (c + 1) * 0.18 + r * 0.22) * 38 * Math.cos(time * 0.7 + (c + 1) * 0.08) * (1 - nextDistNorm) +
              Math.cos(time * 0.85 + (c + 1) * 0.2 - r * 0.18) * 34 * Math.sin(time * 0.5 + r * 0.12) * nextDistNorm
            ) * scale;
            const nextScreenX = originX + nextXWorld * scale;
            const nextScreenY = originY + yOffset - nextElevation;

            ctx.beginPath();
            ctx.moveTo(screenX, screenY);
            ctx.lineTo(nextScreenX, nextScreenY);
            ctx.strokeStyle = `rgba(${rCol}, ${gCol}, ${bCol}, ${(baseAlpha * 0.22).toFixed(3)})`;
            ctx.stroke();
          }
        }
      }

      animationFrameId = requestAnimationFrame(render);
    };

    render();

    return () => {
      cancelAnimationFrame(animationFrameId);
      window.removeEventListener("resize", handleResize);
    };
  }, []);

  return (
    <canvas
      ref={canvasRef}
      className={`absolute inset-0 w-full h-full pointer-events-none ${className}`}
      style={{ background: "#05050A" }}
    />
  );
}
