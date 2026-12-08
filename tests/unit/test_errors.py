import json
from typing import Any

import pytest

from app.api.errors import PROBLEM_JSON, document_problems, is_json, problem_response


def test_problem_response_builds_the_body_and_media_type() -> None:
    response = problem_response(409, "A client with this email already exists")

    assert response.status_code == 409
    assert response.media_type == PROBLEM_JSON == "application/problem+json"
    assert json.loads(bytes(response.body)) == {
        "type": "about:blank",
        "title": "Conflict",
        "status": 409,
        "detail": "A client with this email already exists",
    }


def test_problem_response_passes_headers_and_extension_members() -> None:
    response = problem_response(
        503, "A dependency is down", {"Retry-After": "5"}, dependencies={"ollama": "down"}
    )

    assert response.headers["Retry-After"] == "5"
    assert json.loads(bytes(response.body))["dependencies"] == {"ollama": "down"}


def test_the_422_title_follows_rfc_9110() -> None:
    response = problem_response(422, "The request is not valid")

    assert json.loads(bytes(response.body))["title"] == "Unprocessable Content"


def test_the_413_title_follows_rfc_9110() -> None:
    response = problem_response(413, "Content Too Large")

    assert json.loads(bytes(response.body))["title"] == "Content Too Large"


@pytest.mark.parametrize(
    ("content_type", "expected"),
    [
        ("application/json", True),
        ("application/json; charset=utf-8", True),
        ("APPLICATION/JSON", True),
        ("application/merge-patch+json", True),
        (None, False),
        ("", False),
        ("text/plain", False),
        ("text/json", False),
        ("application/jsonp", False),
        ("application/x-www-form-urlencoded", False),
    ],
)
def test_is_json(content_type: str | None, expected: bool) -> None:
    assert is_json(content_type) is expected


def test_error_responses_documented_as_json_become_problem_json() -> None:
    def response(model: str) -> dict[str, Any]:
        return {
            "description": model,
            "content": {"application/json": {"schema": {"$ref": f"#/components/schemas/{model}"}}},
        }

    schema = {
        "paths": {
            "/x": {
                "get": {
                    "responses": {
                        "200": response("Thing"),
                        "404": response("Problem"),
                        "503": response("HealthProblem"),
                    }
                }
            }
        }
    }

    responses = document_problems(schema)["paths"]["/x"]["get"]["responses"]

    assert responses["200"] == response("Thing")
    for code, model in (("404", "Problem"), ("503", "HealthProblem")):
        assert responses[code] == {
            "description": model,
            "content": {PROBLEM_JSON: {"schema": {"$ref": f"#/components/schemas/{model}"}}},
        }
