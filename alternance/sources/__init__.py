"""Connecteurs vers les sources d'offres."""
from . import francetravail, labonnealternance, smartrecruiters, workday
from ._outils import SourceNonConfiguree  # noqa: F401


SOURCES = {
    "labonnealternance": labonnealternance,
    "francetravail": francetravail,
    "workday": workday,
    "smartrecruiters": smartrecruiters,
}
