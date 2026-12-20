// Zoom à la molette et déplacement par glisser : on ne fait que changer le viewBox du SVG.
import { useCallback, useEffect, useRef, useState, type PointerEvent } from "react";

type Box = { x: number; y: number; w: number; h: number };
// Vue de départ : le plan entier.
const HOME: Box = { x: 20, y: 40, w: 920, h: 920 };

export function usePanZoom() {
  const [box, setBox] = useState(HOME);
  const [svg, setSvg] = useState<SVGSVGElement | null>(null);
  const drag = useRef<{ x: number; y: number; moved: boolean } | null>(null);

  // Agrandit ou réduit la vue en gardant le point visé immobile.
  const zoom = useCallback((factor: number, center?: { x: number; y: number }) => {
    setBox((b) => {
      const w = Math.min(1400, Math.max(150, b.w * factor));
      const k = w / b.w;
      const c = center ?? { x: b.x + b.w / 2, y: b.y + b.h / 2 };
      return { x: c.x - (c.x - b.x) * k, y: c.y - (c.y - b.y) * k, w, h: b.h * k };
    });
  }, []);

  useEffect(() => {
    if (!svg) return;
    const onWheel = (e: WheelEvent) => {
      e.preventDefault();
      const point = new DOMPoint(e.clientX, e.clientY).matrixTransform(svg.getScreenCTM()!.inverse());
      zoom(e.deltaY > 0 ? 1.15 : 1 / 1.15, point);
    };
    svg.addEventListener("wheel", onWheel, { passive: false });
    return () => svg.removeEventListener("wheel", onWheel);
  }, [svg, zoom]);

  // Glisser : on ne considère le geste qu'au-delà de 4 px, sinon c'est un clic.
  const handlers = {
    onPointerDown: (e: PointerEvent) => {
      drag.current = { x: e.clientX, y: e.clientY, moved: false };
    },
    onPointerMove: (e: PointerEvent) => {
      const d = drag.current;
      if (!d || !svg || e.buttons !== 1) return;
      const dx = e.clientX - d.x;
      const dy = e.clientY - d.y;
      if (!d.moved && Math.hypot(dx, dy) < 4) return;
      if (!d.moved) svg.setPointerCapture(e.pointerId);
      const scale = svg.getScreenCTM()!.a;
      drag.current = { x: e.clientX, y: e.clientY, moved: true };
      setBox((b) => ({ ...b, x: b.x - dx / scale, y: b.y - dy / scale }));
    },
  };

  return {
    ref: setSvg,
    viewBox: `${box.x} ${box.y} ${box.w} ${box.h}`,
    handlers,
    wasDragged: () => drag.current?.moved ?? false,
    zoomIn: () => zoom(1 / 1.3),
    zoomOut: () => zoom(1.3),
    reset: () => setBox(HOME),
  };
}
