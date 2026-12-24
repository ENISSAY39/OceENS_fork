"""Production appelle son LLM par l'URL donnée par l'enseignant, staging par Mistral.

Lab 3, étape 6 : sur production seulement, `DEFAULT_PROVIDER_BASE_URL` vient
d'un secret qui contient l'URL donnée ; staging garde `https://api.mistral.ai/v1`
et ne doit jamais recevoir cette URL. Les deux déploiements passent par la même
action, qui écrivait l'URL de Mistral en dur pour les deux : elle la reçoit
désormais de l'appelant.

Le même pas demande `production.json` à la racine de la branche par défaut,
`{ "url": "https://<app>.azurewebsites.net" }`, avec l'URL de production et
rien d'autre.

Les workflows sont relus ici, comme dans `test_revision.py` : rien ne les
exécute avant un push sur la branche par défaut ou une Promotion.
"""

import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
STAGING_WORKFLOW = ROOT / ".github" / "workflows" / "architecture.yml"
PROMOTION_WORKFLOW = ROOT / ".github" / "workflows" / "promote.yml"
DEPLOY_ACTION = ROOT / ".github" / "actions" / "deploy-to-app-service" / "action.yml"
PRODUCTION_JSON = ROOT / "production.json"

MISTRAL = "https://api.mistral.ai/v1"
SECRET = "DEFAULT_PROVIDER_BASE_URL"
SECRET_EXPRESSION = "${{ secrets.DEFAULT_PROVIDER_BASE_URL }}"
INPUT = "default-provider-base-url"


def job_steps(workflow, job):
    return yaml.safe_load(workflow.read_text(encoding="utf-8"))["jobs"][job]["steps"]


def deploy_step(workflow, job):
    (step,) = [
        step
        for step in job_steps(workflow, job)
        if step.get("uses") == "./.github/actions/deploy-to-app-service"
    ]
    return step


def test_production_takes_the_provider_url_from_its_environment_secret():
    step = deploy_step(PROMOTION_WORKFLOW, "promote-production")
    assert step["with"][INPUT] == SECRET_EXPRESSION


def test_the_promotion_stops_before_deploying_if_the_secret_is_missing():
    (check,) = [
        step
        for step in job_steps(PROMOTION_WORKFLOW, "promote-production")
        if step.get("name") == "Check that the production Environment is filled in"
    ]
    assert check["env"][SECRET] == SECRET_EXPRESSION
    assert SECRET in check["run"].split("; do")[0]


def test_staging_keeps_mistral_and_never_gets_the_secret():
    step = deploy_step(STAGING_WORKFLOW, "deploy-staging")
    assert step["with"][INPUT] == MISTRAL
    assert SECRET not in STAGING_WORKFLOW.read_text(encoding="utf-8")


def test_the_deploy_writes_the_url_it_is_given_and_none_of_its_own():
    action = yaml.safe_load(DEPLOY_ACTION.read_text(encoding="utf-8"))
    assert action["inputs"][INPUT]["required"] is True
    (write,) = [
        step
        for step in action["runs"]["steps"]
        if step["name"] == "Write this environment's settings to its app"
    ]
    assert write["env"][SECRET] == "${{ inputs.default-provider-base-url }}"
    assert '"DEFAULT_PROVIDER_BASE_URL=$DEFAULT_PROVIDER_BASE_URL"' in write["run"]
    assert MISTRAL not in DEPLOY_ACTION.read_text(encoding="utf-8")


def test_production_json_names_fork_production_and_nothing_else():
    assert json.loads(PRODUCTION_JSON.read_text(encoding="utf-8")) == {
        "url": "https://oceens-frok-yassine-production.azurewebsites.net"
    }
