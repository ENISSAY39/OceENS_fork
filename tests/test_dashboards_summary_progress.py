"""Les trois tableaux de bord montrent l'avancement des synthèses donné par `progress`.

On se connecte par la connexion de développement, on ouvre la page, et on lit
ce qu'elle affiche. L'exemple chiffré est celui du Spec (#107, « Solution ») :
« 12/85, environ 26 min, 1 en échec » au lieu d'un « 12/85 » nu.
"""

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, delete, select

from oceens.core import auth
from oceens.core.database import create_db_and_tables, engine
from oceens.main import create_app
from oceens.models import Program, Role, Submission, Summary, Survey, User

# Valeur factice, posée par le test : la connexion de développement la demande
# quand elle est définie, et aucune vraie clé n'est lue.
DEV_LOGIN_KEY = "cle-de-test-factice"

PROGRAM = "T27"
ADMIN = "t27.admin@epf.fr"
PROGRAM_MANAGER = "t27.program.manager@epf.fr"
FACILITATOR = "t27.facilitator@epf.fr"


def add_user(session, mail, role):
    user = User(mail=mail)
    session.add(user)
    session.flush()
    session.add(Role(user_id=user.user_id, role=role))


@pytest.fixture
def generating_survey():
    """Un sondage fermé, en génération : 12 faites, 1 en échec, 72 en attente.

    Ce sont les seules synthèses de la file, pour que l'estimation (toute la
    file × 22 s) ait une valeur connue : 72 × 22 s = 1 584 s, environ 26 min.
    """
    create_db_and_tables()
    with Session(engine) as session:
        session.exec(delete(Summary))
        session.add(Program(code=PROGRAM, name="Formation du ticket 27", campus="Cachan"))
        survey = Survey(program=PROGRAM, semester="Automne", school_year="2026-2027", status=2)
        session.add(survey)
        session.flush()
        survey_id = survey.survey_id

        session.add(Submission(survey_id=survey_id))
        add_user(session, ADMIN, "admin")
        add_user(session, PROGRAM_MANAGER, f"program_manager:{PROGRAM}")
        add_user(session, FACILITATOR, f"facilitator:{PROGRAM}")

        def jobs(count, http_status, summary_text=None):
            return [
                Summary(survey_id=survey_id, http_status=http_status, summary_text=summary_text)
                for _ in range(count)
            ]

        session.add_all(jobs(12, 200, "<p>ok</p>") + jobs(1, 504) + jobs(72, 0))
        session.commit()

    yield survey_id

    with Session(engine) as session:
        session.exec(delete(Summary))
        session.exec(delete(Submission).where(Submission.survey_id == survey_id))
        for mail in (ADMIN, PROGRAM_MANAGER, FACILITATOR):
            user = session.exec(select(User).where(User.mail == mail)).one()
            session.exec(delete(Role).where(Role.user_id == user.user_id))
            session.delete(user)
        session.exec(delete(Survey).where(Survey.survey_id == survey_id))
        session.exec(delete(Program).where(Program.code == PROGRAM))
        session.commit()


def signed_in_as(monkeypatch, mail):
    monkeypatch.setattr(auth, "DEV_LOGIN_KEY", DEV_LOGIN_KEY)
    client = TestClient(create_app())
    signed_in = client.post(
        "/dev/login", data={"email": mail, "key": DEV_LOGIN_KEY}, follow_redirects=False
    )
    assert signed_in.status_code == 303
    return client


@pytest.mark.parametrize(
    "mail, page",
    [
        (PROGRAM_MANAGER, "/dashboard/program-manager"),
        (FACILITATOR, "/dashboard/facilitator"),
        (ADMIN, "/dashboard/admin"),
    ],
)
def test_a_dashboard_shows_the_time_left_and_the_failures_not_a_bare_count(
    monkeypatch, generating_survey, mail, page
):
    browser = signed_in_as(monkeypatch, mail)

    response = browser.get(page, follow_redirects=False)

    assert response.status_code == 200
    assert "12/85" in response.text
    assert "environ 26 min" in response.text
    assert "1 en échec" in response.text
