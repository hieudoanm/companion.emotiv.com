'use client';

import { useEffect, useRef, useState } from 'react';

const CHANNEL_COLORS = [
  '#F5F5F5',
  '#D4D4D4',
  '#B8B8B8',
  '#9C9C9C',
  '#808080',
  '#646464'
];

const push = (values: number[], value: number, length: number) => {
  values.push(value);
  if (values.length > length) values.splice(0, values.length - length);
};

export default function DemoVisual() {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const playingRef = useRef(true);
  const [playing, setPlaying] = useState(true);

  useEffect(() => {
    playingRef.current = playing;
  }, [playing]);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    let frame = 0;
    let raf = 0;
    const eeg = Array.from({ length: 8 }, () => [] as number[]);
    const attention: number[] = [];
    const flow: number[] = [];

    const resize = () => {
      const rect = canvas.getBoundingClientRect();
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.max(1, Math.floor(rect.width * dpr));
      canvas.height = Math.max(1, Math.floor(rect.height * dpr));
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    };
    resize();
    const observer = new ResizeObserver(resize);
    observer.observe(canvas);

    const line = (
      values: number[],
      x: number,
      y: number,
      w: number,
      h: number,
      color: string
    ) => {
      if (values.length < 2) return;
      ctx.strokeStyle = color;
      ctx.lineWidth = 2;
      ctx.beginPath();
      values.forEach((value, index) => {
        const px = x + (index / (values.length - 1)) * w;
        const py = y + h - (Math.max(0, Math.min(100, value)) / 100) * h;
        if (index === 0) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      });
      ctx.stroke();
    };

    const draw = () => {
      const { width, height } = canvas.getBoundingClientRect();
      if (playingRef.current) {
        frame += 1;
        const t = frame / 60;
        const focus = 62 + 20 * Math.sin(t * 0.37) + 7 * Math.sin(t * 1.1);
        const flowState = Math.max(
          0,
          Math.min(100, focus + 10 * Math.sin(t * 0.19) - 4)
        );
        push(attention, focus, 140);
        push(flow, flowState, 140);
        for (let ch = 0; ch < 8; ch += 1) {
          const alpha = Math.sin(t * 10 + ch * 0.5) * (1.05 - focus / 180);
          const beta = Math.sin(t * 22 + ch * 0.7) * (0.25 + focus / 150);
          const noise = Math.sin(t * 47 + ch * 9.1) * 0.14;
          push(eeg[ch], alpha + beta + noise, 160);
        }
      }

      ctx.clearRect(0, 0, width, height);
      const gradient = ctx.createLinearGradient(0, 0, width, height);
      gradient.addColorStop(0, '#161616');
      gradient.addColorStop(1, '#0A0A0A');
      ctx.fillStyle = gradient;
      ctx.fillRect(0, 0, width, height);

      ctx.strokeStyle = 'rgba(255,255,255,0.055)';
      ctx.lineWidth = 1;
      for (let gx = 0; gx < width; gx += 42) {
        ctx.beginPath();
        ctx.moveTo(gx, 0);
        ctx.lineTo(gx, height);
        ctx.stroke();
      }
      for (let gy = 0; gy < height; gy += 42) {
        ctx.beginPath();
        ctx.moveTo(0, gy);
        ctx.lineTo(width, gy);
        ctx.stroke();
      }

      const pad = 24;
      const signalH = height * 0.52;
      const rowH = signalH / 8;
      for (let ch = 0; ch < 8; ch += 1) {
        const values = eeg[ch];
        const center = pad + ch * rowH + rowH / 2;
        ctx.strokeStyle = CHANNEL_COLORS[ch % CHANNEL_COLORS.length];
        ctx.globalAlpha = ch < 5 ? 0.88 : 0.45;
        ctx.lineWidth = 1.4;
        ctx.beginPath();
        values.forEach((value, index) => {
          const px = pad + (index / 159) * (width - pad * 2);
          const py = center - value * rowH * 0.34;
          if (index === 0) ctx.moveTo(px, py);
          else ctx.lineTo(px, py);
        });
        ctx.stroke();
      }
      ctx.globalAlpha = 1;

      const chartY = height * 0.66;
      const chartH = height * 0.22;
      ctx.fillStyle = 'rgba(255,255,255,0.045)';
      ctx.fillRect(pad, chartY, width * 0.56 - pad, chartH);
      line(attention, pad, chartY, width * 0.56 - pad, chartH, '#F5F5F5');
      line(flow, pad, chartY, width * 0.56 - pad, chartH, '#9C9C9C');
      ctx.fillStyle = '#A3A3A3';
      ctx.font = '11px Inter, sans-serif';
      ctx.fillText('attention', pad + 10, chartY + 17);
      ctx.fillStyle = '#9C9C9C';
      ctx.fillText('flow', pad + 76, chartY + 17);

      const cx = width * 0.78;
      const cy = height * 0.76;
      const radius = Math.min(width, height) * 0.105;
      const activation = attention.at(-1) ?? 60;
      const glow = ctx.createRadialGradient(cx, cy, 2, cx, cy, radius * 2.2);
      glow.addColorStop(0, `rgba(255,255,255,${0.22 + activation / 300})`);
      glow.addColorStop(1, 'rgba(255,255,255,0)');
      ctx.fillStyle = glow;
      ctx.beginPath();
      ctx.arc(cx, cy, radius * 2.2, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = '#A3A3A3';
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.arc(cx, cy, radius, 0, Math.PI * 2);
      ctx.stroke();
      for (let i = 0; i < 14; i += 1) {
        const angle = (i / 14) * Math.PI * 2 - Math.PI / 2;
        const rr = radius * (i % 2 ? 0.68 : 0.86);
        const x = cx + Math.cos(angle) * rr;
        const y = cy + Math.sin(angle) * rr;
        ctx.fillStyle = i % 3 === 0 ? '#D4D4D4' : '#F5F5F5';
        ctx.beginPath();
        ctx.arc(x, y, i % 3 === 0 ? 3.2 : 2.3, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.fillStyle = '#F5F5F5';
      ctx.font = '600 18px Inter, sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText(`${Math.round(activation)}%`, cx, cy + 6);
      ctx.fillStyle = '#737373';
      ctx.font = '11px Inter, sans-serif';
      ctx.fillText('engagement', cx, cy + 23);
      ctx.textAlign = 'left';

      raf = requestAnimationFrame(draw);
    };

    raf = requestAnimationFrame(draw);
    return () => {
      cancelAnimationFrame(raf);
      observer.disconnect();
    };
  }, []);

  return (
    <div className="border-base-content/10 bg-base-100/70 relative overflow-hidden rounded-2xl border backdrop-blur">
      <div className="border-base-content/10 flex h-11 items-center gap-2 border-b px-4">
        <span className="bg-base-content/30 h-2.5 w-2.5 rounded-full" />
        <span className="bg-base-content/50 h-2.5 w-2.5 rounded-full" />
        <span className="bg-base-content/70 h-2.5 w-2.5 rounded-full" />
        <span className="text-base-content/50 ml-3 text-xs">
          live neurofeedback session
        </span>
        <button
          type="button"
          onClick={() => setPlaying((value) => !value)}
          className="btn btn-xs btn-neutral ml-auto"
        >
          {playing ? 'Pause' : 'Resume'}
        </button>
      </div>
      <canvas
        ref={canvasRef}
        className="block h-[380px] w-full"
        aria-label="Animated EEG neurofeedback demo"
      />
    </div>
  );
}
