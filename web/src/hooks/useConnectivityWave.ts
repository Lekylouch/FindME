import { useEffect, useState } from "react";
import type { Connectivity } from "../api/types";
import { useReducedMotion } from "./useReducedMotion";

/** Niveau atteint par l'onde : +1 toutes les 90 ms (état final direct si animations réduites). */
export function useConnectivityWave(data: Connectivity | null) {
  const reduced = useReducedMotion();
  const [wave, setWave] = useState(-1);

  useEffect(() => {
    if (!data) {
      setWave(-1);
      return;
    }
    const max = Math.max(...data.levels);
    if (reduced) {
      setWave(max);
      return;
    }
    let level = 0;
    setWave(0);
    const timer = setInterval(() => {
      setWave(++level);
      if (level >= max) clearInterval(timer);
    }, 90);
    return () => clearInterval(timer);
  }, [data, reduced]);

  return wave;
}
