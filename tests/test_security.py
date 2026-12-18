from tests.conftest import csrf

def test_admin_route_requires_login(client):
    response = client.get("/admin/dashboard")
    assert response.status_code in (302, 401)

def test_participant_cannot_access_admin(client):
    token = csrf(client)
    client.post("/participant/register", data={"csrf_token":token,"full_name":"Test User","email":"test@example.com","password":"LongPassword123"})
    token = csrf(client)
    client.post("/participant/login", data={"csrf_token":token,"email":"test@example.com","password":"LongPassword123"})
    response = client.get("/admin/dashboard")
    assert response.status_code == 403

def test_csrf_rejects_missing_token(client):
    response = client.post("/participant/register", data={"full_name":"Test User","email":"test@example.com","password":"LongPassword123"})
    assert response.status_code == 400

def test_sql_injection_login_is_treated_as_data(client):
    token = csrf(client)
    response = client.post("/admin/login", data={"csrf_token":token,"username":"' OR 1=1 --","password":"anything"})
    assert response.status_code == 200
    assert b"Invalid admin credentials" in response.data
