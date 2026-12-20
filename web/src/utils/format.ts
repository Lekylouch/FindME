// Mise en forme des textes affichés.
export const formatDuration = (seconds: number) => `${Math.floor(seconds / 60)} min ${seconds % 60} s`;

export const plural = (count: number, word: string) => `${count} ${word}${count > 1 ? "s" : ""}`;
