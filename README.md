## Components

```mermaid
flowchart LR
    Client -->|HTTP| API[API Gateway]
    API --> App[Lambda / Flask API]
    App --> Sensors[(DynamoDB: sensors)]
    App --> Events[(DynamoDB: events)]
```

## Setup

- Install Docker
- Install Python 3.12
- Install AWS CLI
- Install SAM CLI
- Configure AWS CLI: `aws configure` (region: `eu-north-1`).

## Local run

Run each command in a separate terminal; start Docker first.

```sh
make dynamodb-offline
```

```sh
make app-offline
```

## Query samples

- Create sensor
```sh
curl -s -X POST http://127.0.0.1:5000/sensors -H 'Content-Type: application/json' -d '{"hostname":"sample-sensor","ipaddr":["192.168.1.10"],"os":"Linux","type":"linux"}'
```

- List sensors
```sh
curl -s http://127.0.0.1:5000/sensors
```

- Create event
```sh
curl -s -X POST http://127.0.0.1:5000/events -H 'Content-Type: application/json' -d '{"event_type":"pnew","sensor_id":"SENSOR_ID","pid":1234,"fnam":"/usr/bin/python3"}'
```

- List events
```sh
curl -s http://127.0.0.1:5000/events
```
