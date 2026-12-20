import { useEffect, useState } from "react";
import type { Mst } from "../api/types";

/** Lecture pas à pas de l'arbre couvrant. */
export function useMstPlayback(mst: Mst | null) {
  const total = mst?.steps.length ?? 0;
  const [step, setStep] = useState(0);
  const [playing, setPlaying] = useState(false);

  useEffect(() => {
    setStep(0);
    setPlaying(false);
  }, [mst]);

  useEffect(() => {
    if (!playing) return;
    if (step >= total) {
      setPlaying(false);
      return;
    }
    const timer = setTimeout(() => setStep(step + 1), 60);
    return () => clearTimeout(timer);
  }, [playing, step, total]);

  return {
    step,
    playing,
    onStep: (value: number) => {
      setPlaying(false);
      setStep(Math.min(total, Math.max(0, value)));
    },
    onTogglePlay: () => {
      if (!playing && step >= total) setStep(0);
      setPlaying(!playing);
    },
  };
}
