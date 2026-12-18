import boto3
import json
import os
import hashlib
import hmac
import time
import base64
from datetime import datetime, timezone
from botocore.exceptions import ClientError

dynamodb = boto3.resource("dynamodb")
sfn = boto3.client("stepfunctions")

table = dynamodb.Table(
    os.environ.get("TABLE_NAME", "FireIncidents")
)


def response(status_code, message):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json"
        },
        "body": json.dumps({
            "message": message
        })
    }


def lambda_handler(event, context):

    # Read API Gateway request
    try:
        body = event.get("body", "{}")

        if event.get("isBase64Encoded"):
            body = base64.b64decode(body).decode()

        data = json.loads(body)

        incident_id = data["incidentId"]
        ack_code = data["ackCode"]

        if not isinstance(incident_id, str):
            raise ValueError()

        if not isinstance(ack_code, str):
            raise ValueError()

        if not incident_id or not ack_code:
            raise ValueError()

    except (ValueError, KeyError, TypeError):
        return response(400, "Invalid request")

    # Find incident in DynamoDB
    result = table.get_item(
        Key={"incidentId": incident_id},
        ConsistentRead=True
    )

    item = result.get("Item")

    if not item:
        return response(403, "Invalid acknowledgement")

    # Verify ACK code
    submitted_hash = hashlib.sha256(
        ack_code.encode()
    ).hexdigest()

    stored_hash = item.get("ackCodeHash", "")

    if not hmac.compare_digest(
        submitted_hash, stored_hash
    ):
        return response(403, "Invalid ACK code")

    # Check current incident status
    if item.get("status") != "WAITING_ACK":
        return response(409, "Incident is not waiting")

    # Check acknowledgement deadline
    if int(time.time()) >= int(item["ackDeadline"]):
        return response(409, "Acknowledgement expired")

    # Send callback to Step Functions
    try:
        sfn.send_task_success(
            taskToken=item["taskToken"],
            output=json.dumps({
                "incidentId": incident_id,
                "acknowledged": True,
                "acknowledgedAt": datetime.now(
                    timezone.utc
                ).isoformat()
            })
        )

    except ClientError as error:
        error_code = error.response["Error"]["Code"]

        if error_code in [
            "TaskTimedOut",
            "TaskDoesNotExist",
            "InvalidToken"
        ]:
            return response(
                409, "Task expired or unavailable"
            )

        print("Callback error:", error_code)
        return response(500, "Callback failed")

    return response(
        200, "Acknowledgement accepted"
    )
