def g(d, *chemin, defaut=None):
    """Lecture tolérante d'un champ imbriqué : g(job, "offer", "title")."""
    for c in chemin:
        if isinstance(d, dict):
            d = d.get(c)
        elif isinstance(d, list) and isinstance(c, int) and -len(d) <= c < len(d):
            d = d[c]
        else:
            return defaut
    return defaut if d is None else d


class SourceNonConfiguree(Exception):
    """Levée quand une source n'a pas ses identifiants ou sa configuration."""


def non_configuree(message):
    return SourceNonConfiguree(message)
