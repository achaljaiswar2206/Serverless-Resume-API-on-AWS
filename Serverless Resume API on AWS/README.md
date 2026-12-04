# Serverless Resume REST API on AWS

A production-style, fully tested **Serverless Resume REST API** built with **Python 3.12**, **AWS Lambda**, **Amazon API Gateway (REST API)**, **Amazon DynamoDB**, and **AWS SAM**.

## Objectives
- Expose a structured, read-only REST API for resume data backed by a live NoSQL database.
- Implement DynamoDB single-table design with `GetItem`, `Query`, and `PutItem`.
- Enforce API security using API Gateway API keys, usage plans, rate throttling, monthly quotas, and least-privilege IAM roles.
- Provide reproducible Infrastructure as Code (`template.yaml`), automated Pytest unit tests, and complete local/cloud workflows.

## Features
- **7 RESTful `GET` Endpoints**: Complete resume (`/resume`) and 6 section-specific endpoints (`/personal`, `/experience`, `/education`, `/skills`, `/projects`, `/certifications`).
- **Single-Table DynamoDB Design**: Partition Key `PK = RESUME#PROFILE` and section-based Sort Keys (`SK`).
- **API Key & Usage Plan Protection**: Enforces `x-api-key` header, 5 req/sec rate limit, 10 burst limit, and 10,000 requests/month quota.
- **Structured JSON Logging**: CloudWatch-ready JSON logs with request IDs, HTTP method, path, and status codes.
- **CORS & Error Handling**: Standardized JSON responses (`200`, `400`, `404`, `405`, `500`) with `Decimal`-safe serialization.
- **Offline Unit Testing**: Full Pytest suite using `moto` and `unittest.mock` with zero AWS credentials required.

## Technology Stack
- **Language:** Python 3.12
- **Compute:** AWS Lambda
- **API Management:** Amazon API Gateway (REST API, `prod` stage)
- **Database:** Amazon DynamoDB (`ServerlessResumeTable`)
- **IaC:** AWS SAM / CloudFormation
- **SDK:** Boto3
- **Testing:** Pytest, Moto, pytest-cov, cfn-lint

## Project Folder Structure

```text
├── src/
│   ├── __init__.py
│   ├── app.py              # Lambda handler, routing, structured logging
│   ├── database.py         # DynamoDB repository (GetItem, Query, PutItem)
│   ├── response.py         # JSON/Decimal encoder, CORS, response builders
│   └── resume.json         # Sample resume data for seeding DynamoDB
├── tests/
│   ├── __init__.py
│   ├── test_app.py         # Lambda endpoint & error handling tests
│   ├── test_database.py    # DynamoDB & seeding tests with Moto
│   └── test_api.py         # SAM template, API key & IAM policy checks
├── events/
│   └── api_event.json      # Sample API Gateway proxy event
├── scripts/
│   └── seed_database.py    # CLI script to seed DynamoDB from resume.json
├── docs/
│   ├── architecture.md     # Request flow, service responsibilities & Mermaid diagram
│   ├── api_documentation.md# Full endpoint specs & sample responses
│   └── deployment_guide.md # Step-by-step AWS SAM deployment guide
├── template.yaml           # AWS SAM / CloudFormation template
├── requirements.txt        # Runtime dependencies
├── requirements-dev.txt    # Test & lint dependencies
├── samconfig.toml.example  # Example SAM deploy configuration
├── .env.example            # Example environment variables
├── .gitignore
└── README.md
```

## AWS Architecture

Requests flow from the client through Amazon API Gateway (which validates `x-api-key` and enforces usage plan throttling/quotas) into AWS Lambda, which queries Amazon DynamoDB and returns structured JSON. See [architecture.md](docs/architecture.md) for the full Mermaid diagram and service breakdown.

## DynamoDB Schema

Table Name: `ServerlessResumeTable` (`PAY_PER_REQUEST`, encryption at rest & PITR enabled)

| Partition Key (`PK`) | Sort Key (`SK`) | Description |
| --- | --- | --- |
| `RESUME#PROFILE` | `PERSONAL` | Name, title, contact placeholders, summary, links |
| `RESUME#PROFILE` | `EXPERIENCE` | Work history and highlights |
| `RESUME#PROFILE` | `EDUCATION` | Degrees, institutions, honors |
| `RESUME#PROFILE` | `SKILLS` | Technical skills list and categories |
| `RESUME#PROFILE` | `PROJECTS` | Featured engineering projects |
| `RESUME#PROFILE` | `CERTIFICATIONS` | Cloud and technical certifications |

## API Endpoints

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/resume` | Complete resume (DynamoDB `Query`) |
| `GET` | `/resume/personal` | Personal info & links (`GetItem`) |
| `GET` | `/resume/experience` | Work experience (`GetItem`) |
| `GET` | `/resume/education` | Education history (`GetItem`) |
| `GET` | `/resume/skills` | Technical skills (`GetItem`) |
| `GET` | `/resume/projects` | Projects (`GetItem`) |
| `GET` | `/resume/certifications` | Certifications (`GetItem`) |

See [api_documentation.md](docs/api_documentation.md) for full request/response examples.

## Local Setup & Testing (Windows PowerShell)

```powershell
# 1. Create and activate virtual environment
python -m venv .venv
.venv\Scripts\Activate.ps1

# 2. Install runtime and development dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt

# 3. Run unit tests
pytest -v

# 4. Run tests with coverage
pytest -v --cov=src --cov-report=term-missing

# 5. Validate CloudFormation/SAM template
cfn-lint template.yaml
sam validate
```

### Local API Emulation with AWS SAM CLI
```powershell
sam build
sam local start-api
```
> Note: `sam local start-api` requires Docker Desktop and AWS SAM CLI installed locally.

## AWS Deployment

```powershell
# 1. Verify AWS identity and region
aws sts get-caller-identity
aws configure get region

# 2. Validate and build
sam validate
sam build

# 3. Deploy stack
sam deploy --guided

# 4. Seed DynamoDB
python scripts/seed_database.py --table-name ServerlessResumeTable
```

See [deployment_guide.md](docs/deployment_guide.md) for retrieving the API endpoint URL and securely fetching the API key from AWS.

## API Testing Examples

```powershell
# PowerShell example
Invoke-RestMethod -Uri "https://<api-id>.execute-api.<region>.amazonaws.com/prod/resume/skills" -Headers @{ "x-api-key" = $ApiKeyValue }
```

```bash
# curl example
curl -s -H "x-api-key: YOUR_API_KEY" https://<api-id>.execute-api.<region>.amazonaws.com/prod/resume/skills
```

## Security Features
- **Least-Privilege IAM Role:** Lambda can only invoke `dynamodb:GetItem` and `dynamodb:Query` on `ServerlessResumeTable`, plus write to its own CloudWatch Log Group.
- **API Key & Throttling:** All endpoints require `x-api-key` and are capped at 5 req/sec (burst 10) and 10,000 req/month.
- **Zero Hardcoded Secrets:** Table name and CORS origin are injected via environment variables; `.env` and `samconfig.toml` are gitignored.
- **Encryption & Recovery:** DynamoDB server-side encryption (SSE) and Point-in-Time Recovery (PITR) are enabled.

## Troubleshooting
- **`403 Forbidden` from API Gateway:** Ensure the `x-api-key` header is included and matches the key attached to the `prod` Usage Plan.
- **`404 Not Found` from Lambda:** Verify `scripts/seed_database.py` has been run against `ServerlessResumeTable`.
- **`sam` command not found:** Install the AWS SAM CLI and restart PowerShell so it is available on `PATH`.

## Cleanup
```powershell
sam delete --stack-name serverless-resume-api
```

## Future Improvements
- Add GitHub Actions CI/CD workflow to run `pytest`, `cfn-lint`, and `sam deploy` on merge to `main`.
- Add custom domain name with Amazon Route 53 and AWS Certificate Manager (ACM).
- Add AWS WAF rules in front of API Gateway for additional rate-based IP filtering.
