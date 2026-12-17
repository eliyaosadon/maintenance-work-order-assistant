"""Local HTTP backend for reporting a fault to Machine A."""

import argparse
import json
import sqlite3
from contextlib import closing
from http import HTTPStatus
from pathlib import Path
from wsgiref.simple_server import make_server

from intake_sources import DEFAULT_KNOWLEDGE
from machine_a import new_envelope, prepare_request, stop
from understand import understand_demo, understand_with_openai


REPORTS_PATH = "/api/reports"
MAX_BODY_BYTES = 64 * 1024
CONFLICT_CODES = {"ACTIVE_FAULT_DUPLICATE", "REQUEST_REPLAY", "REQUEST_ID_CONFLICT"}


def store_attempt(state_db, envelope):
    """Keep an audit snapshot for each intake attempt without modifying work orders."""
    with closing(sqlite3.connect(state_db)) as connection, connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS intake_attempts (
                id INTEGER PRIMARY KEY,
                request_id TEXT NOT NULL,
                envelope_json TEXT NOT NULL
            )
            """
        )
        connection.execute(
            "INSERT INTO intake_attempts (request_id, envelope_json) VALUES (?, ?)",
            (envelope["request_id"], json.dumps(envelope, ensure_ascii=False)),
        )


def json_response(start_response, status, payload, extra_headers=()):
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = [
        ("Content-Type", "application/json; charset=utf-8"),
        ("Content-Length", str(len(body))),
        ("Cache-Control", "no-store"),
        *extra_headers,
    ]
    start_response(f"{status.value} {status.phrase}", headers)
    return [body]


def intake_error(start_response, status, code, message):
    envelope = stop(new_envelope(), "intake", "BLOCKED", code, message)
    return json_response(start_response, status, envelope)


def result_status(envelope):
    if envelope["ready_for_plan"]:
        return HTTPStatus.OK
    if envelope["status"] == "FAILED":
        return HTTPStatus.SERVICE_UNAVAILABLE
    if envelope["error"]["code"] in CONFLICT_CODES:
        return HTTPStatus.CONFLICT
    return HTTPStatus.UNPROCESSABLE_ENTITY


def create_app(*, work_orders_path, state_db, knowledge_path=DEFAULT_KNOWLEDGE,
               understand=understand_with_openai):
    """Create a WSGI app that accepts JSON reports and returns the handoff envelope."""
    def app(environ, start_response):
        if environ["PATH_INFO"] != REPORTS_PATH:
            return json_response(start_response, HTTPStatus.NOT_FOUND, {"error": "Unknown route."})
        if environ["REQUEST_METHOD"] != "POST":
            return json_response(
                start_response, HTTPStatus.METHOD_NOT_ALLOWED,
                {"error": "Use POST to submit a report."}, [("Allow", "POST")],
            )
        content_type = environ.get("CONTENT_TYPE", "").partition(";")[0].strip().lower()
        if content_type != "application/json":
            return intake_error(
                start_response, HTTPStatus.UNSUPPORTED_MEDIA_TYPE,
                "UNSUPPORTED_MEDIA_TYPE", "Set Content-Type to application/json.",
            )

        try:
            length = int(environ.get("CONTENT_LENGTH", ""))
        except ValueError:
            length = 0
        if length <= 0:
            return intake_error(
                start_response, HTTPStatus.BAD_REQUEST,
                "INVALID_JSON", "Send a nonempty UTF-8 JSON body with its content length.",
            )
        if length > MAX_BODY_BYTES:
            return intake_error(
                start_response, HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
                "BODY_TOO_LARGE", "The JSON body must be no larger than 64 KiB.",
            )
        try:
            body = environ["wsgi.input"].read(length)
            if len(body) != length:
                raise ValueError("Incomplete request body")
            payload = json.loads(body.decode("utf-8"))
        except (OSError, ValueError, RecursionError):
            return intake_error(
                start_response, HTTPStatus.BAD_REQUEST,
                "INVALID_JSON", "Send a complete UTF-8 JSON body.",
            )

        envelope = prepare_request(
            payload, work_orders_path=work_orders_path, knowledge_path=knowledge_path,
            understand=understand,
        )
        try:
            store_attempt(state_db, envelope)
        except sqlite3.Error:
            stop(
                envelope, "intake", "FAILED", "STATE_STORE_ERROR",
                "Could not save the intake state.",
            )
        return json_response(start_response, result_status(envelope), envelope)

    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work-orders", required=True, type=Path, help="Read-only work-order snapshot")
    parser.add_argument("--knowledge", type=Path, default=DEFAULT_KNOWLEDGE)
    parser.add_argument("--state-db", type=Path, default=Path("machine-a-state.sqlite3"))
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--demo", action="store_true", help="Use keyword extraction without OpenAI")
    args = parser.parse_args()

    app = create_app(
        work_orders_path=args.work_orders, state_db=args.state_db, knowledge_path=args.knowledge,
        understand=understand_demo if args.demo else understand_with_openai,
    )
    with make_server("127.0.0.1", args.port, app) as server:
        print(f"Machine A listening on http://127.0.0.1:{server.server_port}{REPORTS_PATH}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
