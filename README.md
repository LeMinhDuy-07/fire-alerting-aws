# Fire Alerting with Notification Escalation

## Project Information
- Course: Cloud Computing
- Supervisor: Huynh Xuan Phung
- Student ID: 25110010
- AWS Region: us-east-1

## Overview
A serverless fire alerting system that detects
simulated fire events, sends notifications, waits
for acknowledgement, and escalates alerts to a
supervisor when a timeout occurs.

## AWS Services
- AWS IoT Core
- AWS Step Functions
- Amazon SNS
- AWS Lambda
- Amazon API Gateway
- Amazon DynamoDB
- Amazon CloudWatch
- AWS IAM (LabRole)

## Proposed Architecture

```mermaid
flowchart TD
    A[Simulated Sensor] --> B[AWS IoT Core]
    B --> C[IoT Rule]
    C --> D[Step Functions]
    D --> E[Lambda]
    E --> F[SNS Responsible Person]
    E --> K[(DynamoDB)]
    F --> G{Wait for ACK}
    G -->|Acknowledged| H[Update Status]
    G -->|Timeout| I[SNS Supervisor]
    I --> K
    H --> K
    J[API Gateway] --> L[Lambda Callback]
    L --> G
```

## Week 1 Progress
- [x] Analyze project requirements
- [x] Design system architecture
- [x] Initialize AWS Learner Lab
- [x] Verify IAM LabRole trust policy
- [x] Create DynamoDB FireIncidents table
- [x] Test incident data storage
- [x] Create SNS topics
- [x] Configure resource tags
- [x] Initialize GitHub repository

## Week 2 Plan
- [ ] Implement Lambda functions
- [ ] Create Step Functions workflow
- [ ] Implement task token callback
- [ ] Create API Gateway
- [ ] Configure IoT Rule
- [ ] Perform integration testing

## Resource Tags
- Project: FireAlert
- Owner: 25110010

## AI Assistance
ChatGPT is used for architecture reference,
configuration guidance, and debugging.
All AWS resources are deployed and tested
by the student in AWS Academy Learner Lab.

## Disclaimer
This project simulates fire alerts for educational
purposes and is not a real emergency response system.
## Week 2 - Core System Implementation

### Completed Tasks

- [x] Implemented five AWS Lambda functions.
- [x] Created the FireAlertWorkflow state machine.
- [x] Implemented task token callback mechanism.
- [x] Integrated SNS email notifications.
- [x] Created HTTP API Gateway for acknowledgement.
- [x] Implemented a 60-second acknowledgement timeout.
- [x] Implemented automatic notification escalation.
- [x] Integrated AWS IoT Core with Step Functions.
- [x] Exported deployed source code to GitHub.

### Lambda Functions

| Function | Responsibility |
|---|---|
| FireCreateIncident | Create and store fire incidents |
| FireNotifyResponsible | Send alert and generate ACK code |
| FireAcknowledge | Validate acknowledgement requests |
| FireMarkAcknowledged | Update incident status |
| FireEscalate | Notify supervisor after timeout |

### IoT Configuration

- Rule: FireDetectionRule
- MQTT topic: fire/sensor/data
- Simulation threshold: temperature >= 60 or smoke detected
- Workflow: FireAlertWorkflow

### Testing Results

| Test Case | Result |
|---|---|
| Create fire incident | Passed |
| Send alert email | Passed |
| Invalid ACK code - HTTP 403 | Passed |
| Valid ACK code - HTTP 200 | Passed |
| Automatic escalation after timeout | Passed |
| DynamoDB status update | Passed |
| MQTT workflow integration | Passed |

### Current Limitations

- API authentication and rate limiting require improvement.
- Monitoring and logging will be enhanced in Week 3.
- Deployment configuration is specific to the AWS lab.
- This system is an educational simulation, not a certified fire safety system.

## Week 3 - Planned Tasks

- Improve API security.
- Configure CloudWatch logging and monitoring.
- Implement infrastructure as code.
- Conduct additional integration tests.
- Monitor AWS resource costs.
