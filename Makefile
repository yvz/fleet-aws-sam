PYTHON ?= python3.12

VENV = venv
export VIRTUAL_ENV := $(abspath $(VENV))
export PATH := $(VIRTUAL_ENV)/bin:$(PATH)

AWS_REGION ?= eu-north-1
STACK_NAME ?= en1-yakoyu-fleet
DYNAMODB_PORT ?= 8000
DYNAMODB_ENDPOINT ?= http://localhost:$(DYNAMODB_PORT)
SENSORS_TABLE ?= sensors
EVENTS_TABLE ?= events
FLEET_API_FUNCTION ?= FleetApiFunction
FLEET_API ?= http://127.0.0.1:5000

python-venv:
	$(PYTHON) -m venv $(VENV) && $(VENV)/bin/python -m pip install -r requirements.txt

python-clean:
	rm -rf $(VENV) .pytest_cache

dynamodb-config:
	AWS_ACCESS_KEY_ID=local AWS_SECRET_ACCESS_KEY=local aws dynamodb create-table --endpoint-url $(DYNAMODB_ENDPOINT) --region $(AWS_REGION) --table-name $(SENSORS_TABLE) --attribute-definitions AttributeName=id,AttributeType=S --key-schema AttributeName=id,KeyType=HASH --billing-mode PAY_PER_REQUEST || true
	AWS_ACCESS_KEY_ID=local AWS_SECRET_ACCESS_KEY=local aws dynamodb create-table --endpoint-url $(DYNAMODB_ENDPOINT) --region $(AWS_REGION) --table-name $(EVENTS_TABLE) --attribute-definitions AttributeName=id,AttributeType=S --key-schema AttributeName=id,KeyType=HASH --billing-mode PAY_PER_REQUEST || true

dynamodb-list-tables:
	AWS_ACCESS_KEY_ID=local AWS_SECRET_ACCESS_KEY=local aws dynamodb list-tables --endpoint-url $(DYNAMODB_ENDPOINT) --region $(AWS_REGION)

dynamodb-scan-sensors:
	AWS_ACCESS_KEY_ID=local AWS_SECRET_ACCESS_KEY=local aws dynamodb scan --endpoint-url $(DYNAMODB_ENDPOINT) --region $(AWS_REGION) --table-name $(SENSORS_TABLE)

dynamodb-scan-events:
	AWS_ACCESS_KEY_ID=local AWS_SECRET_ACCESS_KEY=local aws dynamodb scan --endpoint-url $(DYNAMODB_ENDPOINT) --region $(AWS_REGION) --table-name $(EVENTS_TABLE)

dynamodb-offline:
	docker run --rm -p $(DYNAMODB_PORT):$(DYNAMODB_PORT) amazon/dynamodb-local -jar DynamoDBLocal.jar -inMemory -sharedDb

app-offline: python-venv dynamodb-config
	DYNAMODB_ENDPOINT=$(DYNAMODB_ENDPOINT) SENSORS_TABLE=$(SENSORS_TABLE) EVENTS_TABLE=$(EVENTS_TABLE) python -m app.flask_app

app-validate:
	sam validate

app-build:
	sam build

app-deploy:
	sam deploy --config-file samconfig.toml --config-env default --no-confirm-changeset

app-undeploy:
	aws cloudformation delete-stack --stack-name $(STACK_NAME) --region $(AWS_REGION)

app-logs:
	sam logs --stack-name $(STACK_NAME) --region $(AWS_REGION) --tail

app-clean:
	rm -rf .aws-sam

get-sensors:
	curl --fail --silent "$(FLEET_API)/sensors"

test: python-venv
	FLEET_API=$(FLEET_API) pytest -v ./tests/smoke.py
