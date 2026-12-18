import boto3
import os
import secrets
import hashlib
import time

dynamodb = boto3.resource("dynamodb")
sns = boto3.client("sns")

table = dynamodb.Table(
    os.environ.get("TABLE_NAME", "FireIncidents")
)


def lambda_handler(event, context):

    incident_id = event["incident"]["incidentId"]
    task_token = event["taskToken"]

    # Generate a secure acknowledgement code
    ack_code = secrets.token_urlsafe(24)

    ack_hash = hashlib.sha256(
        ack_code.encode()
    ).hexdigest()

    deadline = int(time.time()) + 60

    # Store callback information in DynamoDB
    result = table.update_item(
        Key={"incidentId": incident_id},
        UpdateExpression=(
            "SET #st = :waiting, "
            "taskToken = :token, "
            "ackCodeHash = :hash, "
            "ackDeadline = :deadline"
        ),
        ConditionExpression="#st = :detected",
        ExpressionAttributeNames={
            "#st": "status"
        },
        ExpressionAttributeValues={
            ":waiting": "WAITING_ACK",
            ":detected": "DETECTED",
            ":token": task_token,
            ":hash": ack_hash,
            ":deadline": deadline
        },
        ReturnValues="ALL_NEW"
    )

    incident = result["Attributes"]

    # Get AWS region and account automatically
    parts = context.invoked_function_arn.split(":")
    partition = parts[1]
    region = parts[3]
    account_id = parts[4]

    topic_arn = os.environ.get(
        "RESPONSIBLE_TOPIC_ARN",
        f"arn:{partition}:sns:{region}:{account_id}:"
        "FireAlert-Responsible"
    )

    ack_url = os.environ.get(
        "ACK_URL", "API endpoint not configured yet"
    )

    message = (
        "SIMULATED FIRE ALERT - TEST ONLY\n\n"
        f"Incident ID: {incident_id}\n"
        f"Sensor ID: {incident['sensorId']}\n"
        f"Location: {incident['location']}\n"
        f"Temperature: {incident['temperature']} C\n"
        f"Smoke detected: {incident['smokeDetected']}\n\n"
        "Status: WAITING_ACK\n"
        "Acknowledgement timeout: 60 seconds\n"
        f"ACK Code: {ack_code}\n"
        f"API Endpoint: {ack_url}\n\n"
        "No real emergency action is required."
    )

    # Publish alert to SNS
    try:
        response = sns.publish(
            TopicArn=topic_arn,
            Subject="[TEST] Fire Alert - ACK Required",
            Message=message
        )
    except Exception:
        table.update_item(
            Key={"incidentId": incident_id},
            UpdateExpression=(
                "SET #st = :failed "
                "REMOVE taskToken, ackCodeHash, ackDeadline"
            ),
            ExpressionAttributeNames={
                "#st": "status"
            },
            ExpressionAttributeValues={
                ":failed": "NOTIFY_FAILED"
            }
        )
        raise

    return {
        "incidentId": incident_id,
        "status": "WAITING_ACK",
        "messageId": response["MessageId"]
    }
