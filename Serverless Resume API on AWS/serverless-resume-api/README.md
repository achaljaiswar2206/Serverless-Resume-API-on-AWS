# Deploy a Serverless Resume API on AWS

## 1. Project Overview
This project implements a **Serverless Resume REST API** on Amazon Web Services (AWS) using **Python 3.12**, **AWS Lambda**, **Amazon API Gateway**, **Amazon DynamoDB**, and **AWS CloudFormation**.

It is designed to be completely beginner-friendly and deployable **100% through the AWS Management Console** in a web browser—with **no AWS CLI, no AWS SAM CLI, and no Docker** required on your Windows computer.

---

## 2. Objectives
- Build a serverless backend without managing any EC2 servers.
- Store structured resume sections in a NoSQL database (**Amazon DynamoDB**) using a single-table `PK` / `SK` design.
- Expose clean RESTful `GET` endpoints using **Amazon API Gateway** and a single **AWS Lambda** Python function.
- Automate all AWS infrastructure using an **AWS CloudFormation** YAML template.
- Secure the API with **API Key authentication**, **throttling**, and **monthly usage quotas**.
- Verify functionality locally with **pytest** unit tests before deploying to AWS.

---

## 3. Technologies Used
| Technology | Role in Project |
| :--- | :--- |
| **Python 3.12** | Lambda runtime & local unit tests |
| **AWS Lambda** | Serverless compute handling all API routes |
| **Amazon API Gateway** | REST API (`prod` stage), routing, API key auth, throttling |
| **Amazon DynamoDB** | NoSQL database (`ResumeData` table with `PK` and `SK`) |
| **AWS CloudFormation** | Infrastructure as Code (IaC) YAML automation |
| **Amazon S3** | Hosts the `resume_handler.zip` deployment package |
| **AWS IAM** | Least-privilege execution role for Lambda |
| **JSON** | Resume data format and API request/response payloads |
| **Postman / Browser** | Testing authenticated and unauthenticated API calls |

---

## 4. Architecture Explanation

```text
Client (Postman / Browser)
   │  GET /resume (Header: x-api-key)
   ▼
Amazon API Gateway (prod stage, Usage Plan + API Key)
   │  AWS_PROXY Integration
   ▼
AWS Lambda (Python 3.12 - resume_handler.py)
   │  boto3 GetItem / Query (IAM Role)
   ▼
Amazon DynamoDB (Table: ResumeData | PK: PROFILE, SK: PERSONAL/EXPERIENCE/EDUCATION/SKILLS)
```

### How DynamoDB & Lambda Work Together
- The DynamoDB table **`ResumeData`** uses a composite primary key:
  - **Partition Key (`PK`)**: `String` — set to `"PROFILE"` for all items.
  - **Sort Key (`SK`)**: `String` — identifies the section:
    - `PERSONAL`
    - `EXPERIENCE`
    - `EDUCATION`
    - `SKILLS`
- When you call a section endpoint such as `GET /resume/personal`, `resume_handler.py` calls `table.get_item(Key={"PK": "PROFILE", "SK": "PERSONAL"})` and returns that section as JSON.
- When you call `GET /resume`, `resume_handler.py` queries all items where `PK = "PROFILE"` and combines them into a single JSON object with keys `personal`, `experience`, `education`, and `skills`.

---

## 5. Project Folder Structure

```text
serverless-resume-api/
│
├── lambda/
│   └── resume_handler.py      # Single Python Lambda handler for all routes
│
├── data/
│   └── resume.json            # Sample resume data (edit with your details)
│
├── tests/
│   ├── test_resume.py         # Unit tests for AWS Lambda handler (mocked DynamoDB)
│   └── test_local_api.py      # Unit tests for local FastAPI server
│
├── cloudformation/
│   └── template.yaml          # Complete AWS CloudFormation IaC template
│
├── local_api.py               # Local FastAPI server (runs without AWS)
├── requirements.txt           # Python dependencies
├── README.md                  # Documentation, deployment & testing guide
└── .gitignore                 # Git ignore rules
```

---

## 6. API Endpoint Documentation

All endpoints require the `x-api-key` HTTP header.

| Method | Endpoint | DynamoDB Key (`PK` / `SK`) | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/resume` | `PROFILE` / *(all)* | Returns the complete resume |
| `GET` | `/resume/personal` | `PROFILE` / `PERSONAL` | Returns personal info & summary |
| `GET` | `/resume/experience` | `PROFILE` / `EXPERIENCE` | Returns work experience |
| `GET` | `/resume/education` | `PROFILE` / `EDUCATION` | Returns education & certifications |
| `GET` | `/resume/skills` | `PROFILE` / `SKILLS` | Returns technical skills |

### HTTP Status Codes
- `200 OK` — Resume data retrieved successfully.
- `403 Forbidden` — Missing or invalid `x-api-key` header (enforced by API Gateway).
- `404 Not Found` — Route does not exist or resume item is missing in DynamoDB.
- `405 Method Not Allowed` — Non-`GET` HTTP method used.
- `500 Internal Server Error` — Unexpected backend/DynamoDB error.

---

## 7. Run & Test Locally (No AWS Account Required)

You can run and demonstrate the entire Resume API locally on your computer using **FastAPI** and `data/resume.json`—no AWS account, AWS CLI, SAM CLI, or Docker required.

### Step 1: Create & Activate a Virtual Environment (Recommended)
Open PowerShell inside `serverless-resume-api/` and run:
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### Step 2: Install Requirements
```powershell
python -m pip install -r requirements.txt
```

### Step 3: Start the FastAPI Server
```powershell
python -m uvicorn local_api:app --reload
```
The local API will start at `http://127.0.0.1:8000`.

### Step 4: Open Swagger Documentation
Open your browser and go to:
- **Swagger UI:** `http://127.0.0.1:8000/docs`

Click the **Authorize** button (top-right in Swagger UI) and enter the default local API key:
```text
local-dev-key-123
```
*(You can customize this key by setting the `LOCAL_API_KEY` environment variable before starting `uvicorn`.)*

### Step 5: Test All Five Endpoints
In Swagger UI (or Postman with header `x-api-key: local-dev-key-123`), test:
1. `GET http://127.0.0.1:8000/resume`
2. `GET http://127.0.0.1:8000/resume/personal`
3. `GET http://127.0.0.1:8000/resume/experience`
4. `GET http://127.0.0.1:8000/resume/education`
5. `GET http://127.0.0.1:8000/resume/skills`

### Run Automated Unit Tests
Run both the AWS Lambda tests (`test_resume.py`) and local FastAPI tests (`test_local_api.py`):
```powershell
python -m pytest -v
```
Expected output: **21 passed** (11 Lambda handler tests + 10 local FastAPI tests).

---

## 8. Step-by-Step AWS Management Console Deployment Guide

> **No CLI Required:** Every step below uses only your web browser and Windows File Explorer.

### Step 1: Create or Sign In to an AWS Account
1. Go to [https://aws.amazon.com](https://aws.amazon.com) and click **Sign In to the Console** (or **Create an AWS Account** if you are new).
2. Sign in as the **Root user** or an **IAM user** with administrator permissions.

### Step 2: Open the AWS Management Console
1. After signing in, select your preferred AWS Region in the top-right corner (for example, **US East (N. Virginia) `us-east-1`**).
2. Keep the same region selected for all steps below.

### Step 3: Prepare the Lambda Deployment ZIP File
1. On your Windows computer, open `serverless-resume-api\lambda\`.
2. Right-click **`resume_handler.py`** → **Compress to...** → **ZIP file** (on Windows 10: **Send to** → **Compressed (zipped) folder**).
3. Name the ZIP file **`resume_handler.zip`**.
   > **Important:** `resume_handler.py` must be at the root of the ZIP file (not inside an extra nested folder), because the CloudFormation template sets `Handler: resume_handler.lambda_handler`.

### Step 4: Upload the Deployment Package to an S3 Bucket
1. In the AWS Console search bar, type **S3** and open **Amazon S3**.
2. Click **Create bucket**.
3. Enter a globally unique **Bucket name** (for example, `my-serverless-resume-code-12345`) in the **same region** you selected in Step 2, leave the default settings, and click **Create bucket**.
4. Click your new bucket name, click **Upload** → **Add files**, select **`resume_handler.zip`**, and click **Upload**.
5. Note down your **Bucket name** (you will enter it in CloudFormation).

### Step 5: Open CloudFormation
1. In the AWS Console search bar, type **CloudFormation** and open **AWS CloudFormation**.
2. Click **Create stack** → **With new resources (standard)**.

### Step 6: Upload the `template.yaml` File
1. Under **Specify template**, choose **Upload a template file**.
2. Click **Choose file** and select `serverless-resume-api\cloudformation\template.yaml`.
3. Click **Next**.

### Step 7: Create a CloudFormation Stack
1. Enter a **Stack name**, for example: `serverless-resume-api`.
2. Under **Parameters**:
   - **LambdaCodeBucket**: Enter the S3 bucket name from Step 4.
   - **LambdaCodeKey**: Leave as `resume_handler.zip`.
   - **TableName**: Leave as `ResumeData`.
3. Click **Next**.

### Step 8: Configure Stack Parameters and Deploy
1. On **Configure stack options**, leave the defaults and click **Next**.
2. On the **Review and create** page, scroll to the bottom and check:
   - `[x]` **I acknowledge that AWS CloudFormation might create IAM resources with custom names.**
3. Click **Submit**.

### Step 9: Wait for `CREATE_COMPLETE`
1. You will be taken to the stack's **Events** tab. Click the refresh icon every ~15 seconds.
2. Within 1–2 minutes, the stack status will change to **`CREATE_COMPLETE`**.
3. Open the **Outputs** tab and note down:
   - `ApiBaseUrl` (e.g., `https://abc123xyz.execute-api.us-east-1.amazonaws.com/prod`)
   - `ResumeEndpoint`
   - `ApiKeyId`

### Step 10: Verify DynamoDB Table and Load Sample Records
1. In the AWS Console search bar, open **DynamoDB** → **Tables** → click **`ResumeData`**.
2. Verify the Partition key is `PK (String)` and Sort key is `SK (String)`.
3. Click **Explore table items** → **Create item**.
4. Switch the editor to **JSON view** (toggle off *View DynamoDB JSON* so you can paste standard JSON).
5. Open `data/resume.json` on your computer and create **4 items** by pasting each section object one by one (`personal`, `experience`, `education`, and `skills`) and clicking **Create item** after each:
   - Item 1: `PK: "PROFILE"`, `SK: "PERSONAL"` (the `"personal"` object from `data/resume.json`)
   - Item 2: `PK: "PROFILE"`, `SK: "EXPERIENCE"` (the `"experience"` object from `data/resume.json`)
   - Item 3: `PK: "PROFILE"`, `SK: "EDUCATION"` (the `"education"` object from `data/resume.json`)
   - Item 4: `PK: "PROFILE"`, `SK: "SKILLS"` (the `"skills"` object from `data/resume.json`)
   > Customize the text in `data/resume.json` with your own name, email, education, experience, and skills!

### Step 11: Verify the Lambda Function
1. In the AWS Console search bar, open **Lambda** → **Functions**.
2. Click **`serverless-resume-api-resume-handler`**.
3. Open the **Configuration** → **Environment variables** tab and verify `TABLE_NAME` is `ResumeData`.
4. (Optional) Open the **Test** tab, create a test event with:
   ```json
   {
     "httpMethod": "GET",
     "path": "/resume/personal"
   }
   ```
   Click **Test** and verify a `200` status code with your personal JSON data.

### Step 12: Test the API Gateway Endpoints
1. In the AWS Console search bar, open **API Gateway** → **APIs** → click **`serverless-resume-api-api`**.
2. In the left menu, click **Resources** to see `/resume`, `/resume/personal`, `/resume/experience`, `/resume/education`, and `/resume/skills`.
3. Click **Stages** → **`prod`** to confirm the `prod` stage is deployed and active.

### Step 13: Configure and Obtain the API Key
1. In **API Gateway** (left menu), click **API keys**.
2. Click **`serverless-resume-api-api-key`**.
3. Next to **API key**, click **Show** and copy the secret key value.

### Step 14: Verify Throttling and Usage Plan Configuration
1. In **API Gateway** (left menu), click **Usage plans** → **`serverless-resume-api-usage-plan`**.
2. Verify:
   - **Rate**: `5` requests per second
   - **Burst**: `10` requests
   - **Quota**: `1000` requests per month
   - **Associated stages**: `serverless-resume-api-api` / `prod`
   - **Associated API keys**: `serverless-resume-api-api-key`

---

## 9. API Testing with Postman

Replace `<ApiBaseUrl>` with your `ApiBaseUrl` from CloudFormation Outputs and `<YOUR_API_KEY>` with the key from Step 13.

### Sample Requests (Authenticated)

1. **Full Resume**
   - **Method:** `GET`
   - **URL:** `<ApiBaseUrl>/resume`
   - **Header:** `x-api-key: <YOUR_API_KEY>`
   - **Expected Status:** `200 OK`

2. **Personal Info**
   - **Method:** `GET`
   - **URL:** `<ApiBaseUrl>/resume/personal`
   - **Header:** `x-api-key: <YOUR_API_KEY>`
   - **Expected Status:** `200 OK`
   - **Expected JSON Response:**
     ```json
     {
       "full_name": "YOUR FULL NAME (e.g., Alex Morgan)",
       "title": "Cloud & Python Developer",
       "email": "your.email@example.com",
       "phone": "+1-555-019-2834",
       "location": "City, State / Country",
       "linkedin": "https://www.linkedin.com/in/your-profile",
       "github": "https://github.com/your-username",
       "summary": "Entry-level Cloud Engineer and Python Developer with hands-on experience building serverless REST APIs using AWS Lambda, API Gateway, DynamoDB, and CloudFormation."
     }
     ```

3. **Work Experience**
   - **Method:** `GET`
   - **URL:** `<ApiBaseUrl>/resume/experience`
   - **Header:** `x-api-key: <YOUR_API_KEY>`
   - **Expected Status:** `200 OK`

4. **Education & Certifications**
   - **Method:** `GET`
   - **URL:** `<ApiBaseUrl>/resume/education`
   - **Header:** `x-api-key: <YOUR_API_KEY>`
   - **Expected Status:** `200 OK`

5. **Technical Skills**
   - **Method:** `GET`
   - **URL:** `<ApiBaseUrl>/resume/skills`
   - **Header:** `x-api-key: <YOUR_API_KEY>`
   - **Expected Status:** `200 OK`

### Unauthorized Request Testing
- Send a `GET` request to `<ApiBaseUrl>/resume` **without** the `x-api-key` header (or with a wrong key).
- **Expected Status:** `403 Forbidden`
- **Expected JSON Response:**
  ```json
  {
    "message": "Forbidden"
  }
  ```

---

## 10. Security Features
- **API Key Authentication:** Every `GET` method has `ApiKeyRequired: true`, blocking unauthorized requests at API Gateway before Lambda is even invoked.
- **Rate Limiting & Quotas:** Usage Plan enforces 5 req/sec rate limit, 10 burst limit, and 1,000 requests/month quota to prevent abuse and unexpected billing.
- **Least-Privilege IAM Role:** Lambda only has `dynamodb:GetItem` and `dynamodb:Query` permissions scoped strictly to the `ResumeData` table ARN, plus CloudWatch Logs write access.

---

## 11. Expected Output
- CloudFormation stack reaches `CREATE_COMPLETE` with all 11+ resources provisioned automatically.
- Authenticated `GET` requests return structured JSON with HTTP `200 OK`.
- Unauthenticated requests return HTTP `403 Forbidden`.
- All 11 local unit tests pass offline with `python -m pytest -v`.

---

## 12. Conclusion
This project demonstrates how to design, build, test, secure, and automate a production-style **Serverless Resume API** on AWS using **Python**, **AWS Lambda**, **Amazon API Gateway**, **Amazon DynamoDB**, and **AWS CloudFormation**—all deployable cleanly from the AWS Management Console without local CLI dependencies.
