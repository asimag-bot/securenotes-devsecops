"""Notes CRUD and search."""

from __future__ import annotations

from flask.testing import FlaskClient

from tests.conftest import create_note, csrf_token, signup_and_login


def test_create_view_edit_delete(client: FlaskClient) -> None:
    signup_and_login(client, "alice")
    assert client.get("/notes/new").status_code == 200
    note_id = create_note(client, "First note", "line one\nline two")

    page = client.get(f"/notes/{note_id}").get_data(as_text=True)
    assert "First note" in page
    assert "line one\nline two" in page

    assert client.get(f"/notes/{note_id}/edit").status_code == 200
    token = csrf_token(client, f"/notes/{note_id}/edit")
    response = client.post(
        f"/notes/{note_id}/edit",
        data={"csrf_token": token, "title": "Renamed", "body": "new body"},
    )
    assert response.status_code == 302
    page = client.get(f"/notes/{note_id}").get_data(as_text=True)
    assert "Renamed" in page
    assert "new body" in page

    assert "will be deleted" in client.get(f"/notes/{note_id}/delete").get_data(as_text=True)
    token = csrf_token(client, f"/notes/{note_id}/delete")
    assert client.post(f"/notes/{note_id}/delete", data={"csrf_token": token}).status_code == 302
    assert client.get(f"/notes/{note_id}").status_code == 404


def test_list_and_search(client: FlaskClient) -> None:
    signup_and_login(client, "bob")
    assert "You have no notes yet" in client.get("/notes").get_data(as_text=True)
    create_note(client, "Groceries", "milk and bread")
    create_note(client, "Holiday plan", "book the train")

    page = client.get("/notes").get_data(as_text=True)
    assert "Groceries" in page
    assert "Holiday plan" in page

    page = client.get("/notes?q=TRAIN").get_data(as_text=True)  # case-insensitive, body search
    assert "Holiday plan" in page
    assert "Groceries" not in page

    page = client.get("/notes?q=nothing-matches").get_data(as_text=True)
    assert "No notes match your search" in page


def test_search_length_is_limited(client: FlaskClient) -> None:
    signup_and_login(client, "carol")
    page = client.get("/notes", query_string={"q": "x" * 500}).get_data(as_text=True)
    assert "Search is limited to 100 characters" in page


def test_note_validation(client: FlaskClient) -> None:
    signup_and_login(client, "dave")
    token = csrf_token(client, "/notes/new")
    empty = client.post("/notes/new", data={"csrf_token": token, "title": "   ", "body": "x"})
    assert empty.status_code == 200
    assert "This field is required." in empty.get_data(as_text=True)
    long_title = client.post("/notes/new", data={"csrf_token": token, "title": "t" * 201})
    assert long_title.status_code == 200
    assert "cannot be longer than 200" in long_title.get_data(as_text=True)
    long_body = client.post(
        "/notes/new", data={"csrf_token": token, "title": "ok", "body": "b" * 10_001}
    )
    assert long_body.status_code == 200


def test_unknown_route_and_method(client: FlaskClient) -> None:
    response = client.get("/nope")
    assert response.status_code == 404
    assert "We could not find that page." in response.get_data(as_text=True)
    assert client.delete("/notes").status_code == 405
