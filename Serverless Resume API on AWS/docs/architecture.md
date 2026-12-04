# Architecture Documentation — Serverless Resume API on AWS

## Overview

The Serverless Resume REST API uses a fully managed, serverless AWS architecture that separates API management, stateless compute, and single-table NoSQL storage. Every endpoint is protected by an API Gateway API key and governed by a usage plan with request throttling and a monthly quota.

## Request Flow

```
Client
  |
  v
Amazon API Gateway
  |
  v
API Key Validation
  |
  v
AWS Lambda
  |
  v
Amazon DynamoDB
  |
  v
JSON Response to Client
```

1. **Client** sends an HTTPS `GET` request to an API Gateway endpoint (for example, `/prod/resume/skills`) with the `x-api-key` header.
2. **Amazon API Gateway (REST API)** terminates TLS, evaluates CORS headers, and validates the `x-api-key` header against the configured Usage Plan (rate limit, burst limit, and monthly quota).
3. **AWS Lambda (Python 3.12)** receives the API Gateway proxy integration event in `src.app.lambda_handler`, normalizes the route, and delegates data retrieval to `src.database.ResumeRepository`.
4. **Amazon DynamoDB** executes either `GetItem` (for individual section endpoints) or `Query` (for `GET /resume`) against `ServerlessResumeTable` using `PK = RESUME#PROFILE`.
5. **JSON Response to Client** is formatted by `src.response` with standardized `status`/`data` (or `status`/`error`) envelopes, appropriate HTTP status codes (`200`, `404`, `405`, `500`), and CORS headers.

## Mermaid Architecture Diagram

```mermaid
flowchart LR
    Client["Client (curl / Postman / Web App)"] -->|HTTPS GET + x-api-key| APIGW["Amazon API Gateway\n(REST API - prod stage)"]
    APIGW -->|Validates x-api-key\n5 req/s, Burst 10, 10k/mo| UsagePlan["API Key & Usage Plan"]
    APIGW -->|Lambda Proxy Integration| Lambda["AWS Lambda\n(Python 3.12 - src.app.lambda_handler)"]
    Lambda -->|GetItem / Query\nLeast-Privilege IAM Role| DDB[("Amazon DynamoDB\nServerlessResumeTable\nPK: RESUME#PROFILE")]
    Lambda -->|Structured JSON Logs| CW["Amazon CloudWatch Logs\n(/aws/lambda/...)"]
    Seed["scripts/seed_database.py\n(Offline/Deploy Step)"] -->|PutItem from src/resume.json| DDB
```

## AWS Service Responsibilities

| AWS Service | Responsibility |
| --- | --- |
| **Amazon API Gateway (REST API)** | Exposes the 7 `GET` endpoints under the `prod` stage, enforces `x-api-key` authentication, applies rate/burst throttling and monthly quotas via Usage Plan, and forwards proxy events to Lambda. |
| **AWS Lambda (Python 3.12)** | Executes stateless request routing, input validation, DynamoDB data retrieval, structured JSON logging, and HTTP response formatting. |
| **Amazon DynamoDB** | Stores all resume sections in a single table (`ServerlessResumeTable`) using `PK` (`RESUME#PROFILE`) and `SK` (`PERSONAL`, `EXPERIENCE`, `EDUCATION`, `SKILLS`, `PROJECTS`, `CERTIFICATIONS`) with on-demand billing and encryption at rest. |
| **AWS IAM** | Enforces least-privilege access via a dedicated Lambda execution role limited to `dynamodb:GetItem`, `dynamodb:Query` on `ServerlessResumeTable`, and CloudWatch log stream writes. |
| **Amazon CloudWatch Logs** | Captures structured JSON logs emitted by Lambda with a 30-day retention policy for observability and troubleshooting. |
| **AWS SAM / CloudFormation** | Defines and provisions all infrastructure resources reproducibly in `template.yaml`. |
