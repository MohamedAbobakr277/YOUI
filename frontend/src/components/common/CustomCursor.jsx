import { useEffect, useRef } from "react";

export default function CustomCursor() {
  const cursorRef = useRef(null);
  const ringRef = useRef(null);

  useEffect(() => {
    const finePointer = window.matchMedia("(pointer: fine)").matches;
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (!finePointer || reduced) return undefined;

    let frame = 0;
    let x = -100;
    let y = -100;
    let ringX = x;
    let ringY = y;
    const move = (event) => {
      x = event.clientX;
      y = event.clientY;
      document.documentElement.style.setProperty("--pointer-x", `${x}px`);
      document.documentElement.style.setProperty("--pointer-y", `${y}px`);
      if (!frame) frame = requestAnimationFrame(render);
    };
    const render = () => {
      ringX += (x - ringX) * 0.16;
      ringY += (y - ringY) * 0.16;
      if (cursorRef.current) cursorRef.current.style.transform = `translate3d(${x}px, ${y}px, 0)`;
      if (ringRef.current) ringRef.current.style.transform = `translate3d(${ringX}px, ${ringY}px, 0)`;
      if (Math.abs(x - ringX) + Math.abs(y - ringY) > 0.5) {
        frame = requestAnimationFrame(render);
      } else {
        frame = 0;
      }
    };
    const setHover = (event) => {
      if (event.target.closest("a, button, iframe, [role='button']")) {
        document.body.classList.add("cursor-hover");
      } else {
        document.body.classList.remove("cursor-hover");
      }
    };
    window.addEventListener("pointermove", move, { passive: true });
    window.addEventListener("pointerover", setHover, { passive: true });
    return () => {
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerover", setHover);
      cancelAnimationFrame(frame);
      document.body.classList.remove("cursor-hover");
    };
  }, []);

  return (
    <>
      <span className="custom-cursor" ref={cursorRef} aria-hidden="true" />
      <span className="custom-cursor-ring" ref={ringRef} aria-hidden="true" />
    </>
  );
}
