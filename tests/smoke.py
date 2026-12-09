import os
from datetime import datetime, timezone
from uuid import UUID, uuid4

import pytest
import requests

FLEET_API = os.getenv("FLEET_API", "http://127.0.0.1:5000/").rstrip("/")
SENSOR = {"hostname": "host123", "ipaddr": ["10.0.0.2", "192.168.1.5"], "os": "Linux host123 6.6.8-arch1-1", "type": "linux"}


def call(method, path, status=200, **kwargs):
    response = requests.request(method, f"{FLEET_API}{path}", timeout=15, **kwargs)
    assert response.status_code == status, response.text
    return response.json()


def check_created(item, payload):
    assert set(item) == set(payload) | {"id", "timestamp"}
    assert UUID(item["id"]).version == 4
    assert item["timestamp"].endswith("Z")
    timestamp = datetime.fromisoformat(item["timestamp"].replace("Z", "+00:00"))
    assert abs((datetime.now(timezone.utc) - timestamp).total_seconds()) < 60
    assert {key: item[key] for key in payload} == payload


@pytest.fixture(scope="module")
def sensor():
    item = call("POST", "/sensors", 201, json=SENSOR)
    check_created(item, SENSOR)
    return item


def test_sensor_and_events(sensor):
    sensor_id = sensor["id"]
    assert call("GET", f"/sensors/{sensor_id}") == sensor
    assert sensor in call("GET", "/sensors")
    assert call("GET", f"/sensors/{sensor_id}/events") == []
    for event_type in ("pnew", "pfio", "pnet"):
        payload = {"event_type": event_type, "sensor_id": sensor_id, "pid": 1234, "fnam": "/foo/bar"}
        event = call("POST", "/events", 201, json=payload)
        check_created(event, payload)
        assert event in call("GET", "/events")
        events = call("GET", f"/sensors/{sensor_id}/events")
        assert event in events
        assert all(item["sensor_id"] == sensor_id for item in events)
        assert all(type(item["pid"]) is int for item in events)
    other = call("POST", "/sensors", 201, json=SENSOR)
    assert other["id"] != sensor_id
    assert call("GET", f"/sensors/{other['id']}/events") == []


@pytest.mark.parametrize("patch", [{"type": "bsd"}, {"hostname": ""}, {"os": 42}, {"ipaddr": []}, {"ipaddr": ["bad"]}, {"ipaddr": ["10.0.0.2", "10.0.0.2"]}, {"id": str(uuid4())}, {"timestamp": "2026-03-16T10:00:00Z"}, {"extra": True}])
def test_invalid_sensor(patch):
    assert "error" in call("POST", "/sensors", 400, json={**SENSOR, **patch})


@pytest.mark.parametrize("field", list(SENSOR))
def test_missing_sensor_field(field):
    call("POST", "/sensors", 400, json={key: value for key, value in SENSOR.items() if key != field})


@pytest.mark.parametrize("patch", [{"event_type": "bad"}, {"sensor_id": "bad"}, {"sensor_id": str(uuid4())}, {"pid": 0}, {"pid": -1}, {"pid": True}, {"pid": "1234"}, {"pid": 1.5}, {"fnam": ""}, {"id": str(uuid4())}, {"timestamp": "2026-03-16T10:00:00Z"}, {"extra": True}])
def test_invalid_event(sensor, patch):
    payload = {"event_type": "pnew", "sensor_id": sensor["id"], "pid": 1234, "fnam": "/foo/bar"}
    assert "error" in call("POST", "/events", 400, json={**payload, **patch})


@pytest.mark.parametrize("field", ["event_type", "sensor_id", "pid", "fnam"])
def test_missing_event_field(sensor, field):
    payload = {"event_type": "pnew", "sensor_id": sensor["id"], "pid": 1234, "fnam": "/foo/bar"}
    del payload[field]
    call("POST", "/events", 400, json=payload)


@pytest.mark.parametrize("path", ["/sensors", "/events"])
@pytest.mark.parametrize("body", ["{", "null", "[]", '"text"', "{}"])
def test_invalid_body(path, body):
    call("POST", path, 400, data=body, headers={"Content-Type": "application/json"})


def test_unknown_sensor():
    sensor_id = uuid4()
    call("GET", f"/sensors/{sensor_id}", 404)
    call("GET", f"/sensors/{sensor_id}/events", 404)
