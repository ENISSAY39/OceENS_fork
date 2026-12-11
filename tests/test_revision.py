"""L'application dit de quel commit elle a été construite.

Le déploiement attend que l'application réponde, mais l'ancien conteneur
répond aussi tant que le nouveau n'a pas démarré. Chaque réponse porte donc
l'en-tête `X-Oceens-Revision`, lu dans `OCEENS_REVISION`, que l'image reçoit du
build (`--build-arg OCEENS_REVISION=$GITHUB_SHA`). L'attente du déploiement ne
réussit que lorsque cet en-tête vaut le commit déployé.

Les trois fichiers qui se passent la valeur (Dockerfile, workflow, action de
déploiement) sont relus ici : renommer la variable ou l'en-tête dans l'un sans
les autres ferait échouer chaque déploiement à la limite d'attente.
"""

from pathlib import Path

from fastapi.testclient import TestClient

from oceens.core.database import create_db_and_tables
from oceens.main import REVISION_HEADER, create_app

ROOT = Path(__file__).resolve().parents[1]
DOCKERFILE = ROOT / "Dockerfile"
WORKFLOW = ROOT / ".github" / "workflows" / "architecture.yml"
DEPLOY_ACTION = ROOT / ".github" / "actions" / "deploy-to-app-service" / "action.yml"


def revision_served(monkeypatch, revision, path="/dev/login"):
    if revision is None:
        monkeypatch.delenv("OCEENS_REVISION", raising=False)
    else:
        monkeypatch.setenv("OCEENS_REVISION", revision)
    create_db_and_tables()
    response = TestClient(create_app()).get(path, follow_redirects=False)
    return response.status_code, response.headers.get(REVISION_HEADER)


def test_the_page_the_deploy_waits_for_names_the_commit(monkeypatch):
    status, revision = revision_served(monkeypatch, "0123abc")
    assert status == 200
    assert revision == "0123abc"


def test_every_response_names_the_commit_even_a_redirect(monkeypatch):
    status, revision = revision_served(monkeypatch, "0123abc", path="/no-such-page")
    assert status == 303
    assert revision == "0123abc"


def test_an_image_built_without_a_revision_says_so(monkeypatch):
    _, revision = revision_served(monkeypatch, None)
    assert revision == "unknown"


def test_the_image_turns_the_build_arg_into_the_setting_the_app_reads():
    dockerfile = DOCKERFILE.read_text(encoding="utf-8")
    assert "ARG OCEENS_REVISION=unknown" in dockerfile
    assert "OCEENS_REVISION=$OCEENS_REVISION" in dockerfile


def test_the_deploy_builds_the_image_with_the_pushed_commit():
    workflow = WORKFLOW.read_text(encoding="utf-8")
    assert '--build-arg "OCEENS_REVISION=$GITHUB_SHA"' in workflow


def test_the_deploy_waits_for_the_header_the_app_sends():
    action = DEPLOY_ACTION.read_text(encoding="utf-8")
    assert REVISION_HEADER.lower() in action.lower()
