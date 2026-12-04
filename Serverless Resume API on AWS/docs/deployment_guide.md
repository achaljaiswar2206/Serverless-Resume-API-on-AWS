# Deployment Guide — Serverless Resume API on AWS

## Prerequisites

1. **AWS Account** with IAM permissions to deploy CloudFormation, SAM, DynamoDB, Lambda, API Gateway, IAM roles, and CloudWatch Logs.
2. **AWS CLI v2** installed and configured (`aws configure`).
3. **AWS SAM CLI** installed (`sam --version`).
4. **Python 3.12** (or compatible Python 3.x with SAM build container `--use-container` if local Python differs).

## Step-by-Step Deployment (Windows PowerShell)

### 1. Verify AWS Identity and Region
```powershell
aws sts get-caller-identity
aws configure get region
```

### 2. Validate and Build the SAM Application
```powershell
sam validate
sam build
```
> If your local Python version differs from `python3.12`, run `sam build --use-container` with Docker running.

### 3. Deploy to AWS
```powershell
sam deploy --guided
```
Recommended answers during guided deploy:
- **Stack Name:** `serverless-resume-api`
- **AWS Region:** `us-east-1` (or your preferred region)
- **Parameter StageName:** `prod`
- **Parameter TableName:** `ServerlessResumeTable`
- **Confirm changes before deploy:** `Y`
- **Allow SAM CLI IAM role creation:** `Y`
- **Save arguments to configuration file:** `Y` (creates `samconfig.toml`, which is gitignored)

### 4. Seed DynamoDB with Sample Resume Data
Preview without writing:
```powershell
python scripts/seed_database.py --dry-run
```
Write items to DynamoDB:
```powershell
python scripts/seed_database.py --table-name ServerlessResumeTable
```

### 5. Retrieve Stack Outputs and API Key Securely
Retrieve the deployed API endpoint URL:
```powershell
aws cloudformation describe-stacks `
  --stack-name serverless-resume-api `
  --query "Stacks[0].Outputs[?OutputKey=='ApiEndpoint'].OutputValue" `
  --output text
```

Retrieve the API Key ID from the stack resources, then fetch its value into a local PowerShell variable (never commit or log the secret value):
```powershell
$ApiKeyId = aws cloudformation describe-stack-resources `
  --stack-name serverless-resume-api `
  --query "StackResources[?ResourceType=='AWS::ApiGateway::ApiKey'].PhysicalResourceId" `
  --output text

$ApiKeyValue = aws apigateway get-api-key `
  --api-key $ApiKeyId `
  --include-value `
  --query "value" `
  --output text
```

### 6. Verify Live Endpoints
```powershell
$BaseUrl = aws cloudformation describe-stacks `
  --stack-name serverless-resume-api `
  --query "Stacks[0].Outputs[?OutputKey=='ApiEndpoint'].OutputValue" `
  --output text

Invoke-RestMethod -Uri "$BaseUrl/personal" -Headers @{ "x-api-key" = $ApiKeyValue }
```
Verify unauthorized requests are rejected (`403 Forbidden`):
```powershell
curl.exe -i "$BaseUrl/personal"
```

### 7. Cleanup (Tear Down Stack)
```powershell
sam delete --stack-name serverless-resume-api
```
