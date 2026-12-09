import os
from datetime import datetime, timezone
from functools import lru_cache
from uuid import uuid4

import boto3
import serverless_wsgi
from boto3.dynamodb.conditions import Attr
from flask import Flask, jsonify, request
from jsonschema import Draft202012Validator, FormatChecker

app = Flask(__name__)

SENSOR_SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "type": "object",
    "required": ["hostname", "ipaddr", "os", "type"],
    "additionalProperties": False,
    "properties": {
        "hostname": {"type": "string", "minLength": 1},
        "ipaddr": {
            "type": "array",
            "minItems": 1,
            "uniqueItems": True,
            "items": {
                "type": "string",
                "anyOf": [{"format": "ipv4"}, {"format": "ipv6"}],
            },
        },
        "os": {"type": "string", "minLength": 1},
        "type": {"enum": ["linux", "mac", "windows"]},
    },
}

EVENT_SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "type": "object",
    "required": ["event_type", "sensor_id", "pid", "fnam"],
    "additionalProperties": False,
    "properties": {
        "event_type": {"enum": ["pnew", "pfio", "pnet"]},
        "sensor_id": {"type": "string", "format": "uuid"},
        "pid": {"type": "integer", "minimum": 1},
        "fnam": {"type": "string", "minLength": 1},
    },
}


@lru_cache
def database():
    options = {"region_name": os.getenv("AWS_REGION", "eu-north-1")}
    endpoint = os.getenv("DYNAMODB_ENDPOINT")
    if endpoint:
        options.update(
            endpoint_url=endpoint,
            aws_access_key_id="local",
            aws_secret_access_key="local",
        )
    return boto3.resource("dynamodb", **options)


def table(name):
    return database().Table(os.getenv(f"{name.upper()}_TABLE", name))


def scan(name, **options):
    items = []
    while True:
        page = table(name).scan(ConsistentRead=True, **options)
        items.extend(page["Items"])
        if "LastEvaluatedKey" not in page:
            return items
        options["ExclusiveStartKey"] = page["LastEvaluatedKey"]


def sensor_by_id(sensor_id):
    return table("sensors").get_item(Key={"id": sensor_id}, ConsistentRead=True).get("Item")


def create(name, schema):
    data = request.get_json(silent=True)
    error = next(Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(data), None)
    if error:
        return jsonify(error=error.message), 400
    if name == "events" and sensor_by_id(data["sensor_id"]) is None:
        return jsonify(error="sensor_id must reference an existing sensor"), 400
    if name == "events":
        data["pid"] = int(data["pid"])
    data.update(id=str(uuid4()), timestamp=datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"))
    table(name).put_item(Item=data)
    return jsonify(data), 201


def events_json(items):
    # DynamoDB returns numbers as Decimal; keep pid a JSON number.
    return jsonify([{**item, "pid": int(item["pid"])} for item in items])


@app.post("/sensors")
def create_sensor():
    return create("sensors", SENSOR_SCHEMA)


@app.get("/sensors")
def list_sensors():
    return jsonify(scan("sensors"))


@app.get("/sensors/<sensor_id>")
def get_sensor(sensor_id):
    sensor = sensor_by_id(sensor_id)
    return jsonify(sensor) if sensor else (jsonify(error="Sensor not found"), 404)


@app.get("/sensors/<sensor_id>/events")
def list_sensor_events(sensor_id):
    if sensor_by_id(sensor_id) is None:
        return jsonify(error="Sensor not found"), 404
    return events_json(scan("events", FilterExpression=Attr("sensor_id").eq(sensor_id)))


@app.post("/events")
def create_event():
    return create("events", EVENT_SCHEMA)


@app.get("/events")
def list_events():
    return events_json(scan("events"))


def handler(event, context):
    return serverless_wsgi.handle_request(app, event, context)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
