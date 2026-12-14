from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass
class Offre:
    source: str
    source_id: str
    titre: str
    entreprise: str = ""
    raison_sociale: str = ""
    url: str = ""
    lieu: str = ""
    description: str = ""
    date_publication: str = ""
    date_debut: str = ""
    type_contrat: str = ""
    lat: float | None = None
    lon: float | None = None
    # Champs calculés par le filtrage
    groupe: str = ""
    cac40: bool = False
    domaines: list[str] = field(default_factory=list)
    annee: str = "inconnu"  # "oui" | "non" | "inconnu"
    distance_km: float | None = None  # distance au centre de recherche (Paris par défaut)

    @property
    def cle(self) -> str:
        return f"{self.source}:{self.source_id}"

    def to_dict(self) -> dict:
        d = asdict(self)
        d["cle"] = self.cle
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "Offre":
        champs = cls.__dataclass_fields__.keys()
        return cls(**{k: v for k, v in d.items() if k in champs})
