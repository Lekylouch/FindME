import { useSyncExternalStore } from "react";

// Vrai si l'utilisateur a demandé moins d'animations dans son système.
const query = window.matchMedia("(prefers-reduced-motion: reduce)");

export const useReducedMotion = () =>
  useSyncExternalStore(
    (onChange) => {
      query.addEventListener("change", onChange);
      return () => query.removeEventListener("change", onChange);
    },
    () => query.matches,
  );
