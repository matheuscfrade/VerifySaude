from datetime import date, datetime


FORMATOS = ("%d/%m/%Y", "%d/%m/%y", "%Y-%m-%d")


def parse_data(valor) -> date | None:
    if valor in (None, ""):
        return None
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    texto = str(valor).strip()
    for fmt in FORMATOS:
        try:
            return datetime.strptime(texto, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Data inválida (use dd/mm/aaaa): {valor}")
