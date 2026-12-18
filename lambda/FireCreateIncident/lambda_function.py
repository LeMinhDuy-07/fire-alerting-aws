import boto3
import uuid
import os
from datetime import datetime, timezone
from decimal import Decimal

dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(
    os.environ.get("TABLE_NAME", "FireIncidents")
)


def lambda_handler(event, context):

    # Validate sensor data
    sensor_id = event["sensorId"]
    location = event["location"]
    temperature = event["temperature"]
    smoke_detected = event["smokeDetected"]

    if not isinstance(smoke_detected, bool):
        raise ValueError("smokeDetected must be a boolean")

    if type(temperature) not in (int, float):
        raise ValueError("temperature must be a number")

    # Generate incident information
    incident_id = str(uuid.uuid4())
    created_at = datetime.now(timezone.utc).isoformat()

    incident = {
        "incidentId": incident_id,
        "sensorId": sensor_id,
        "location": location,
        "temperature": temperature,
        "smokeDetected": smoke_detected,
        "status": "DETECTED",
        "createdAt": created_at
    }

    # Convert temperature for DynamoDB
    item = dict(incident)
    item["temperature"] = Decimal(str(temperature))

    # Save incident
    table.put_item(Item=item)

    print("Incident created:", incident_id)

    # Return data to Step Functions
    return incident
