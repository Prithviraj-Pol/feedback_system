from tests.conftest import csrf

def register_and_login(client):
    token=csrf(client)
    client.post("/participant/register",data={"csrf_token":token,"full_name":"Sample Student","email":"student@example.com","password":"LongPassword123"})
    token=csrf(client)
    client.post("/participant/login",data={"csrf_token":token,"email":"student@example.com","password":"LongPassword123"})

def test_feedback_requires_all_five_answers(client):
    register_and_login(client)
    token=csrf(client)
    response=client.post("/participant/feedback/submit",data={"csrf_token":token,"q_1":"Agree"})
    assert response.status_code == 302
    assert b"Please answer" in client.get("/participant/feedback").data or response.location.endswith("/participant/feedback")

def test_questionnaire_has_five_questions(client):
    register_and_login(client)
    response=client.get("/participant/feedback")
    assert response.status_code == 200
    assert response.data.count(b"QUESTION ") >= 5

def test_complete_submission_is_saved(client, app):
    register_and_login(client)
    token=csrf(client)
    data={"csrf_token":token,"q_1":"Agree","q_2":"Strongly Agree","q_3":"Neutral","q_4":"Disagree","q_5":"Yes","training_topic":"Python security"}
    response=client.post("/participant/feedback/submit",data=data)
    assert response.status_code == 302
    import sqlite3
    db=sqlite3.connect(app.config["DATABASE"])
    assert db.execute("SELECT COUNT(*) FROM feedback_answers").fetchone()[0] == 5
    db.close()
