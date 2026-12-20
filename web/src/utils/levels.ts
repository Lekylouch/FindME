// 8 pas de couleur pour l'onde de connexité : jaune → orange → bleu → bleu nuit.
export const LEVEL_COLORS = ["#FFD400", "#FFAE00", "#F9801D", "#E5573F", "#8E6BBF", "#3F78D6", "#23509F", "#142450"];

export const levelColor = (level: number, max: number) =>
  LEVEL_COLORS[Math.min(7, Math.floor((level * 8) / (max + 1)))];
