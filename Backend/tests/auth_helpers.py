def otp_login(client, app, email: str) -> dict:
    sent = client.post("/api/auth/otp", json={"email": email})
    assert sent.status_code == 200, sent.get_json()
    with app.app_context():
        otp = app.extensions["outbox"][-1]["otp"]
    response = client.post("/api/auth/login", json={"email": email, "otp": otp})
    assert response.status_code == 200, response.get_json()
    return response.get_json()


def signup_and_login(client, payload: dict) -> dict:
    sent = client.post("/api/auth/signup", json=payload)
    assert sent.status_code == 201, sent.get_json()
    return otp_login(client, client.application, payload["email"])
