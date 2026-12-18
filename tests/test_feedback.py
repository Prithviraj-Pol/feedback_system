import json
import re
from tests.conftest import csrf

def register_and_login(client):
    token=csrf(client)
    client.post("/participant/register",data={"csrf_token":token,"full_name":"Sample Student","email":"student@example.com","password":"LongPassword123"})
    token=csrf(client)
    client.post("/participant/login",data={"csrf_token":token,"email":"student@example.com","password":"LongPassword123"})

def login_as_admin(client):
    token=csrf(client)
    res=client.post("/admin/login",data={"csrf_token":token,"username":"admin","password":"ChangeMe123!"})
    assert res.status_code == 302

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

def test_questionnaire_has_no_image_placeholder(client):
    register_and_login(client)
    response=client.get("/participant/feedback")
    assert response.status_code == 200
    assert b"Admin can upload an image" not in response.data
    assert b"image-placeholder" not in response.data
    assert b"question-image" not in response.data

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

def test_admin_pages_remove_image_upload_and_include_charts(client):
    register_and_login(client)
    token=csrf(client)
    data={"csrf_token":token,"q_1":"Agree","q_2":"Strongly Agree","q_3":"Neutral","q_4":"Disagree","q_5":"Yes","training_topic":"Python security"}
    assert client.post("/participant/feedback/submit",data=data).status_code == 302

    login_as_admin(client)

    dashboard = client.get("/admin/dashboard")
    assert dashboard.status_code == 200
    assert b"chart-overall-sentiment" in dashboard.data
    assert b"chart-question-sentiment" in dashboard.data
    assert b"charts.js" in dashboard.data

    analysis = client.get("/admin/analysis")
    assert analysis.status_code == 200
    assert b"Upload question photographs" not in analysis.data
    assert b'enctype="multipart/form-data"' not in analysis.data
    assert b"chart-question-sentiment" in analysis.data
    assert b"chart-training-requests" in analysis.data

    results = client.get("/admin/results")
    assert results.status_code == 200
    assert b"chart-overall-sentiment" in results.data
    assert b"chart-likert-breakdown" in results.data
    assert b"chart-training-requests" in results.data

    match = re.search(r'<script id="analysis-data" type="application/json">(.*?)</script>', results.get_data(as_text=True), re.S)
    assert match is not None
    payload = json.loads(match.group(1))
    assert payload["positive"] == 2
    assert payload["neutral"] == 1
    assert payload["negative"] == 1
    assert payload["yes_count"] == 1
    assert payload["no_count"] == 0
    assert payload["likert_breakdown"]["Strongly Agree"] == 1
    assert payload["likert_breakdown"]["Agree"] == 1
    assert payload["likert_breakdown"]["Neutral"] == 1
    assert payload["likert_breakdown"]["Disagree"] == 1
    assert payload["likert_breakdown"]["Strongly Disagree"] == 0
