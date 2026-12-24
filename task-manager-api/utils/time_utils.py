from datetime import datetime, timezone


def utc_now():
    """Agora em UTC como datetime sem fuso (naive), compatível com as colunas DateTime já gravadas."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
