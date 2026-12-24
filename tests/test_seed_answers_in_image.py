"""Les réponses de démonstration entrent dans l'image.

Le déploiement (staging, production) ne monte aucun dossier : la base SQLite
est reseedée à chaque démarrage depuis les CSV que l'image contient. Sans les
`seed_answers*.csv`, `seed_answers()` écrit "[SEED] … introuvable." et les
sondages seedés n'ont aucune réponse : `generate-summaries` répond alors 409
"Aucune réponse dans ce sondage", et aucune synthèse ne peut être générée.

Le test relit `.dockerignore` comme Docker le fait (motif contre le chemin et
chacun de ses dossiers parents, la dernière règle qui correspond l'emporte,
`!` réinclut) et vérifie qu'aucune règle n'exclut les fichiers que
`core/seed.py` lit.
"""

from fnmatch import fnmatchcase
from pathlib import Path, PurePosixPath

from oceens.core.seed import SEEDED_SURVEYS

ROOT = Path(__file__).resolve().parents[1]
DOCKERIGNORE = ROOT / ".dockerignore"
SEED_DATA = PurePosixPath("src/oceens/seed_data")


def _rules():
    for line in DOCKERIGNORE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        negated = line.startswith("!")
        pattern = line.lstrip("!").strip().strip("/")
        yield negated, pattern


def _matches(pattern, path):
    # Docker exclut un dossier et tout ce qu'il contient : le motif est essayé
    # contre le chemin et chacun de ses parents. `fnmatch` laisse `*` traverser
    # les `/`, plus large que Docker : un faux positif, jamais un oubli.
    candidates = [path, *path.parents]
    return any(
        fnmatchcase(str(candidate), pattern) or fnmatchcase(str(candidate), f"**/{pattern}")
        for candidate in candidates
        if str(candidate) != "."
    )


def _excluded(path):
    excluded = False
    for negated, pattern in _rules():
        if _matches(pattern, path):
            excluded = not negated
    return excluded


def test_the_seeded_answers_are_in_the_build_context():
    answer_files = [SEED_DATA / survey["answers_file"] for survey in SEEDED_SURVEYS]
    assert len(answer_files) == 4
    for path in answer_files:
        assert (ROOT / path).is_file(), path

    assert [str(path) for path in answer_files if _excluded(path)] == []


def test_the_check_sees_an_exclusion():
    # Le test ci-dessus ne passe que si `_excluded` sait dire oui.
    assert _excluded(PurePosixPath(".env"))
    assert _excluded(PurePosixPath("src/oceens/__pycache__/seed.cpython-312.pyc"))
