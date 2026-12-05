"""Install the bundled dashboard resource without changing its stable URL."""
import os
from pathlib import Path
import tempfile

CARD_FILENAME = "formula-series-card.js"
CARD_DIRECTORY = "ha-formulaseries"
CARD_URL = "/local/ha-formulaseries/formula-series-card.js"


def install_card(config_dir: str | Path) -> bool:
    """Copy the bundled card atomically, only when its contents have changed."""
    source = Path(__file__).parent / "frontend" / CARD_FILENAME
    payload = source.read_bytes()
    target = Path(config_dir) / "www" / CARD_DIRECTORY / CARD_FILENAME
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() and target.read_bytes() == payload:
        return False

    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=target.parent, prefix=".formula-card-", delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(payload)
        temporary.chmod(0o644)
        os.replace(temporary, target)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return True
