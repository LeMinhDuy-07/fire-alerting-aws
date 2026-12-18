import boto3
import os
from datetime import datetime, timezone

dynamodb = boto3.resource("dynamodb")
sns = boto3.client("sns")

table = dynamodb.Table(
    os.environ.get("TABLE_NAME", "FireIncidents")
)


def lambda_handler(event, context):

    incident_id = event["incidentId"]

    # Mark incident as escalating
    result = table.update_item(
        Key={"incidentId": incident_id},
        UpdateExpression=(
            "SET #st = :escalating "
            "REMOVE taskToken, ackCodeHash, ackDeadline"
        ),
        ConditionExpression="#st = :waiting",
        ExpressionAttributeNames={
            "#st": "status"
        },
        ExpressionAttributeValues={
            ":waiting": "WAITING_ACK",
            ":escalating": "ESCALATING"
        },
        ReturnValues="ALL_NEW"
    )

    incident = result["Attributes"]

    # Build SNS Topic ARN
    parts = context.invoked_function_arn.split(":")

    topic_arn = os.environ.get(
        "SUPERVISOR_TOPIC_ARN",
        f"arn:{parts[1]}:sns:{parts[3]}:{parts[4]}:"
        "FireAlert-Supervisor"
    )

    message = (
        "SIMULATED FIRE ALERT - TEST ONLY\n\n"
        f"Incident ID: {incident_id}\n"
        f"Sensor ID: {incident['sensorId']}\n"
        f"Location: {incident['location']}\n"
        f"Temperature: {incident['temperature']} C\n"
        f"Smoke detected: {incident['smokeDetected']}\n\n"
        "Status: ESCALATED\n"
        "Acknowledgement timeout reached.\n"
        "Notification sent to supervisor.\n\n"
        "No real emergency action is required."
    )

    # Notify supervisor
    try:
        result = sns.publish(
            TopicArn=topic_arn,
            Subject="[TEST] ESCALATED FIRE ALERT",
            Message=message
        )

    except Exception:
        table.update_item(
            Key={"incidentId": incident_id},
            UpdateExpression="SET #st = :failed",
            ExpressionAttributeNames={
                "#st": "status"
            },
            ExpressionAttributeValues={
                ":failed": "ESCALATION_FAILED"
            }
        )
        raise

    escalated_at = datetime.now(
        timezone.utc
    ).isoformat()

    # Save final status
    table.update_item(
        Key={"incidentId": incident_id},
        UpdateExpression=(
            "SET #st = :escalated, "
            "escalatedAt = :time, "
            "supervisorMessageId = :message"
        ),
        ExpressionAttributeNames={
            "#st": "status"
        },
        ExpressionAttributeValues={
            ":escalated": "ESCALATED",
            ":time": escalated_at,
            ":message": result["MessageId"]
        }
    )

    return {
        "incidentId": incident_id,
        "status": "ESCALATED",
        "escalatedAt": escalated_at,
        "messageId": result["MessageId"]
    }
