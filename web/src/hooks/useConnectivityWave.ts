import { useEffect, useState } from "react";
import type { Connectivity } from "../api/types";

/** Niveau atteint par l'onde : +1 toutes les 90 ms.
 * Elle se joue même si le système demande de réduire les animations : déclenchée par un bouton,
 * elle montre le parcours en largeur, ce qui fait partie de la démonstration. */
export function useConnectivityWave(data: Connectivity | null) {
  const [wave, setWave] = useState(-1);

  useEffect(() => {
    if (!data) {
      setWave(-1);
      return;
    }
    const max = Math.max(...data.levels);
    let level = 0;
    setWave(0);
    const timer = setInterval(() => {
      setWave(++level);
      if (level >= max) clearInterval(timer);
    }, 90);
    return () => clearInterval(timer);
  }, [data]);

  return wave;
}
