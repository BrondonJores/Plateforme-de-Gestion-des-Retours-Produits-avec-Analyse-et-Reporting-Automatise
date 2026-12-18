"""Configuration globale de la plateforme de gestion des retours."""

from pathlib import Path

from pydantic import BaseModel, Field

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATA_DIR = PROJECT_ROOT / "data"
DEFAULT_DB_PATH = DEFAULT_DATA_DIR / "retours.db"
DEFAULT_EXPORTS_DIR = PROJECT_ROOT / "exports_output"


class PlatformConfig(BaseModel):
    """Paramètres configurables de la plateforme."""

    return_window_days: int = Field(
        default=30,
        ge=1,
        le=365,
        description=(
            "Délai maximal (en jours) autorisé entre la date de vente et la demande de retour."
        ),
    )
    currency: str = Field(default="EUR", description="Devise utilisée pour les montants.")
    restocking_fee_rate: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Taux optionnel de frais de restockage appliqué aux retours acceptés.",
    )
    db_path: Path = Field(default=DEFAULT_DB_PATH, description="Chemin vers la base SQLite.")
