
import boto3
import json
import os
import hashlib
import hmac
import time
import base64
import logging
from datetime import datetime, timezone
from botocore.exceptions import ClientError, BotoCoreError

logger = logging.getLogger()
logger.setLevel(logging.INFO)

dynamodb = boto3.resource("dynamodb")
sfn = boto3.client("stepfunctions")

table = dynamodb.Table(
    os.environ.get("TABLE_NAME", "FireIncidents")
)


def response(status_code, message):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Cache-Control": "no-store"
        },
        "body": json.dumps({
            "message": message
        })
    }


def audit(context, action, status_code, level=logging.INFO):
    logger.log(level, json.dumps({
        "service": "FireAcknowledge",
        "requestId": context.aws_request_id,
        "action": action,
        "statusCode": status_code,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }))


def lambda_handler(event, context):

    audit(context, "ACK_REQUEST_RECEIVED", 0)

    # Validate API Gateway request
    try:
        body = event.get("body", "{}")

        if event.get("isBase64Encoded"):
            body = base64.b64decode(
                body, validate=True
            ).decode("utf-8")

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
        audit(context, "INVALID_REQUEST", 400)
        return response(400, "Invalid request")

    # Find incident in DynamoDB
    try:
        result = table.get_item(
            Key={"incidentId": incident_id},
            ConsistentRead=True
        )

    except (ClientError, BotoCoreError):
        audit(context, "DYNAMODB_ERROR", 500, logging.ERROR)
        return response(500, "Internal server error")

    item = result.get("Item")

    if not item:
        audit(context, "INCIDENT_NOT_FOUND", 403)
        return response(403, "Invalid acknowledgement")

    # Verify ACK code
    submitted_hash = hashlib.sha256(
        ack_code.encode()
    ).hexdigest()

    stored_hash = item.get("ackCodeHash", "")

    if not isinstance(stored_hash, str):
        audit(context, "INVALID_STORED_HASH", 500, logging.ERROR)
        return response(500, "Internal server error")

    if not hmac.compare_digest(
        submitted_hash, stored_hash
    ):
        audit(context, "INVALID_ACK_CODE", 403)
        return response(403, "Invalid ACK code")

    # Check incident status
    if item.get("status") != "WAITING_ACK":
        audit(context, "INCIDENT_NOT_WAITING", 409)
        return response(409, "Incident is not waiting")

    # Validate deadline and task token
    try:
        deadline = int(item["ackDeadline"])
        task_token = item["taskToken"]

        if not isinstance(task_token, str) or not task_token:
            raise ValueError()

    except (KeyError, ValueError, TypeError, OverflowError):
        audit(context, "INVALID_INCIDENT_DATA", 500, logging.ERROR)
        return response(500, "Internal server error")

    if int(time.time()) >= deadline:
        audit(context, "ACK_EXPIRED", 409)
        return response(409, "Acknowledgement expired")

    # Send callback to Step Functions
    try:
        sfn.send_task_success(
            taskToken=task_token,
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
            audit(context, "TASK_UNAVAILABLE", 409)
            return response(
                409, "Task expired or unavailable"
            )

        audit(context, "CALLBACK_FAILED", 500, logging.ERROR)
        return response(500, "Callback failed")

    except BotoCoreError:
        audit(context, "CALLBACK_CONNECTION_ERROR", 500, logging.ERROR)
        return response(500, "Callback failed")

    audit(context, "ACK_ACCEPTED", 200)

    return response(
        200, "Acknowledgement accepted"
    )
