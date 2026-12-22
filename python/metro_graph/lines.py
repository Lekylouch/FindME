"""Constantes liées aux lignes de métro."""

# Ordre des lignes tel qu'il apparaît dans pospoints.txt (indispensable au calage des positions).
LINE_ORDER = ["1", "2", "3", "3bis", "4", "5", "6", "7", "7bis",
              "8", "9", "10", "11", "12", "13", "14"]

# Couleurs officielles (charte RATP).
LINE_COLORS = {
    "1": "#FFCE00", "2": "#0064B0", "3": "#9F9825", "3bis": "#98D4E2",
    "4": "#C04191", "5": "#F28E42", "6": "#83C491", "7": "#F3A4BA",
    "7bis": "#83C491", "8": "#CEADD2", "9": "#D5C900", "10": "#E3B32A",
    "11": "#8D5E2A", "12": "#00814F", "13": "#98D4E2", "14": "#662483",
}


def line_rank(line: str) -> int:
    """Rang d'une ligne pour trier proprement ('3bis' juste après '3')."""
    try:
        return LINE_ORDER.index(line)
    except ValueError:
        return len(LINE_ORDER)
