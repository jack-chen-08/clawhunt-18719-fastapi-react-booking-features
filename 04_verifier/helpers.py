def post_json(client, path, payload):
    return client.post(path, json=payload)


def patch_json(client, path, payload):
    return client.patch(path, json=payload)


def ok_data(resp):
    assert resp.status_code < 400, resp.text
    return resp.json()["data"]


def err_code(resp):
    body = resp.json()
    assert "error" in body, body
    return body["error"]["code"]
