# API Documentation — Serverless Resume REST API

**Base URL (after deployment):**
`https://<api-id>.execute-api.<region>.amazonaws.com/prod`

## Authentication & Headers

All `GET` endpoints require an API key configured in Amazon API Gateway.

| Header | Required | Description |
| --- | --- | --- |
| `x-api-key` | Yes | API Gateway key associated with the `prod` Usage Plan |
| `Accept` | No | `application/json` |

### Usage Plan Limits
- **Rate Limit:** 5 requests/second
- **Burst Limit:** 10 requests
- **Monthly Quota:** 10,000 requests/month

---

## Endpoints Summary

| Method | Path | Purpose | DynamoDB Operation |
| --- | --- | --- | --- |
| `GET` | `/resume` | Retrieve the complete resume | `Query` (`PK = RESUME#PROFILE`) |
| `GET` | `/resume/personal` | Retrieve personal profile & links | `GetItem` (`SK = PERSONAL`) |
| `GET` | `/resume/experience` | Retrieve work experience | `GetItem` (`SK = EXPERIENCE`) |
| `GET` | `/resume/education` | Retrieve education history | `GetItem` (`SK = EDUCATION`) |
| `GET` | `/resume/skills` | Retrieve technical skills | `GetItem` (`SK = SKILLS`) |
| `GET` | `/resume/projects` | Retrieve featured projects | `GetItem` (`SK = PROJECTS`) |
| `GET` | `/resume/certifications` | Retrieve certifications | `GetItem` (`SK = CERTIFICATIONS`) |

---

## Endpoint Details

### 1. Get Complete Resume
- **Method:** `GET`
- **Path:** `/resume`
- **Purpose:** Retrieve all available resume sections in a single response.
- **Required Headers:** `x-api-key: YOUR_API_KEY`
- **Possible Status Codes:** `200 OK`, `403 Forbidden`, `404 Not Found`, `429 Too Many Requests`, `500 Internal Server Error`

**Sample Request:**
```bash
curl -s -H "x-api-key: YOUR_API_KEY" https://<api-id>.execute-api.<region>.amazonaws.com/prod/resume
```

**Sample JSON Response (`200 OK`):**
```json
{
  "status": "success",
  "data": {
    "personal": {
      "full_name": "Alex Morgan (Sample Profile)",
      "title": "Senior Cloud & Serverless Backend Engineer",
      "email": "alex.morgan.sample@example.com",
      "phone": "+1-555-0199",
      "location": "Seattle, WA, USA (Sample)"
    },
    "experience": [],
    "education": [],
    "skills": {
      "skills": ["Python", "AWS Lambda", "Amazon API Gateway", "Amazon DynamoDB"]
    },
    "projects": [],
    "certifications": []
  }
}
```

---

### 2. Get Personal Information
- **Method:** `GET`
- **Path:** `/resume/personal`
- **Purpose:** Retrieve personal details, professional summary, and social/professional links.
- **Required Headers:** `x-api-key: YOUR_API_KEY`
- **Possible Status Codes:** `200 OK`, `403 Forbidden`, `404 Not Found`, `429 Too Many Requests`, `500 Internal Server Error`

**Sample Request:**
```bash
curl -s -H "x-api-key: YOUR_API_KEY" https://<api-id>.execute-api.<region>.amazonaws.com/prod/resume/personal
```

**Sample JSON Response (`200 OK`):**
```json
{
  "status": "success",
  "data": {
    "full_name": "Alex Morgan (Sample Profile)",
    "title": "Senior Cloud & Serverless Backend Engineer",
    "email": "alex.morgan.sample@example.com",
    "phone": "+1-555-0199",
    "location": "Seattle, WA, USA (Sample)",
    "summary": "Results-driven Cloud Engineer with 6+ years of experience designing, building, and operating highly available serverless applications on AWS...",
    "links": {
      "github": "https://github.com/sample-alex-morgan",
      "linkedin": "https://www.linkedin.com/in/sample-alex-morgan",
      "portfolio": "https://sample-alex-morgan.example.com"
    }
  }
}
```

---

### 3. Get Work Experience
- **Method:** `GET`
- **Path:** `/resume/experience`
- **Purpose:** Retrieve chronological work history and key accomplishments.
- **Required Headers:** `x-api-key: YOUR_API_KEY`
- **Possible Status Codes:** `200 OK`, `403 Forbidden`, `404 Not Found`, `429 Too Many Requests`, `500 Internal Server Error`

**Sample Request:**
```bash
curl -s -H "x-api-key: YOUR_API_KEY" https://<api-id>.execute-api.<region>.amazonaws.com/prod/resume/experience
```

**Sample JSON Response (`200 OK`):**
```json
{
  "status": "success",
  "data": [
    {
      "company": "CloudScale Solutions (Sample Corp)",
      "role": "Senior AWS Serverless Engineer",
      "location": "Seattle, WA",
      "start_date": "2023-03",
      "end_date": "Present",
      "highlights": [
        "Architected event-driven microservices with AWS Lambda, API Gateway, and DynamoDB handling 10M+ monthly requests."
      ]
    }
  ]
}
```

---

### 4. Get Education
- **Method:** `GET`
- **Path:** `/resume/education`
- **Purpose:** Retrieve academic degrees and honors.
- **Required Headers:** `x-api-key: YOUR_API_KEY`
- **Possible Status Codes:** `200 OK`, `403 Forbidden`, `404 Not Found`, `429 Too Many Requests`, `500 Internal Server Error`

**Sample Request:**
```bash
curl -s -H "x-api-key: YOUR_API_KEY" https://<api-id>.execute-api.<region>.amazonaws.com/prod/resume/education
```

**Sample JSON Response (`200 OK`):**
```json
{
  "status": "success",
  "data": [
    {
      "institution": "State University of Technology (Sample)",
      "degree": "Bachelor of Science",
      "field": "Computer Science",
      "graduation_year": 2020,
      "location": "Austin, TX",
      "honors": "Magna Cum Laude"
    }
  ]
}
```

---

### 5. Get Technical Skills
- **Method:** `GET`
- **Path:** `/resume/skills`
- **Purpose:** Retrieve technical skills list and categorized competencies.
- **Required Headers:** `x-api-key: YOUR_API_KEY`
- **Possible Status Codes:** `200 OK`, `403 Forbidden`, `404 Not Found`, `429 Too Many Requests`, `500 Internal Server Error`

**Sample Request:**
```bash
curl -s -H "x-api-key: YOUR_API_KEY" https://<api-id>.execute-api.<region>.amazonaws.com/prod/resume/skills
```

**Sample JSON Response (`200 OK`):**
```json
{
  "status": "success",
  "data": {
    "skills": ["Python", "AWS", "SQL", "Git"],
    "categories": {
      "cloud_aws": ["AWS Lambda", "Amazon API Gateway", "Amazon DynamoDB"],
      "languages_frameworks": ["Python 3.12", "Boto3", "SQL"]
    }
  }
}
```

---

### 6. Get Projects
- **Method:** `GET`
- **Path:** `/resume/projects`
- **Purpose:** Retrieve notable engineering projects and repository links.
- **Required Headers:** `x-api-key: YOUR_API_KEY`
- **Possible Status Codes:** `200 OK`, `403 Forbidden`, `404 Not Found`, `429 Too Many Requests`, `500 Internal Server Error`

**Sample Request:**
```bash
curl -s -H "x-api-key: YOUR_API_KEY" https://<api-id>.execute-api.<region>.amazonaws.com/prod/resume/projects
```

**Sample JSON Response (`200 OK`):**
```json
{
  "status": "success",
  "data": [
    {
      "name": "Serverless Resume REST API",
      "description": "Production-style serverless REST API built with AWS Lambda, API Gateway REST API, DynamoDB single-table design, and AWS SAM.",
      "technologies": ["Python 3.12", "AWS Lambda", "API Gateway", "DynamoDB", "AWS SAM", "Pytest"],
      "repository_url": "https://github.com/sample-alex-morgan/serverless-resume-api"
    }
  ]
}
```

---

### 7. Get Certifications
- **Method:** `GET`
- **Path:** `/resume/certifications`
- **Purpose:** Retrieve professional cloud and technical certifications.
- **Required Headers:** `x-api-key: YOUR_API_KEY`
- **Possible Status Codes:** `200 OK`, `403 Forbidden`, `404 Not Found`, `429 Too Many Requests`, `500 Internal Server Error`

**Sample Request:**
```bash
curl -s -H "x-api-key: YOUR_API_KEY" https://<api-id>.execute-api.<region>.amazonaws.com/prod/resume/certifications
```

**Sample JSON Response (`200 OK`):**
```json
{
  "status": "success",
  "data": [
    {
      "name": "AWS Certified Solutions Architect - Associate (Sample)",
      "issuer": "Amazon Web Services",
      "issue_date": "2024-05",
      "credential_id": "SAMPLE-SAA-001"
    }
  ]
}
```

---

## Error Responses

### `404 Not Found`
```json
{
  "status": "error",
  "error": {
    "message": "Resume section 'PROJECTS' was not found.",
    "code": "NOT_FOUND"
  }
}
```

### `403 Forbidden` (Missing or invalid `x-api-key` from API Gateway)
```json
{
  "message": "Forbidden"
}
```

### `500 Internal Server Error`
```json
{
  "status": "error",
  "error": {
    "message": "A database error occurred while retrieving resume data.",
    "code": "DATABASE_ERROR"
  }
}
```
