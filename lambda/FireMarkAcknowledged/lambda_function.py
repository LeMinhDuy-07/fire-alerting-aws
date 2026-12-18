import boto3
import os

dynamodb = boto3.resource("dynamodb")

table = dynamodb.Table(
    os.environ.get("TABLE_NAME", "FireIncidents")
)


def lambda_handler(event, context):

    incident_id = event["incidentId"]
    ack = event["acknowledgement"]

    # Validate callback result
    if ack["incidentId"] != incident_id:
        raise ValueError("Incident ID mismatch")

    if ack["acknowledged"] is not True:
        raise ValueError("Invalid acknowledgement")

    acknowledged_at = ack["acknowledgedAt"]

    # Update incident and remove temporary credentials
    table.update_item(
        Key={"incidentId": incident_id},
        UpdateExpression=(
            "SET #st = :acknowledged, "
            "acknowledgedAt = :time "
            "REMOVE taskToken, ackCodeHash, ackDeadline"
        ),
        ConditionExpression="#st = :waiting",
        ExpressionAttributeNames={
            "#st": "status"
        },
        ExpressionAttributeValues={
            ":acknowledged": "ACKNOWLEDGED",
            ":waiting": "WAITING_ACK",
            ":time": acknowledged_at
        }
    )

    return {
        "incidentId": incident_id,
        "status": "ACKNOWLEDGED",
        "acknowledgedAt": acknowledged_at
    }
