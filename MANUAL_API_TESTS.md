# Manual API Testing Guide

## Prerequisites

1. Deploy the stack: `cd infra && cdk deploy`
2. Get your API URL from CloudFormation outputs
3. Get a Cognito authentication token

## Get API URL

```bash
aws cloudformation describe-stacks \
  --query 'Stacks[?contains(StackName, `InfraStack`)].Outputs[?OutputKey==`ApiUrl`].OutputValue' \
  --output text
```

## Test Each Endpoint

### 1. Upload Paper (POST /papers)

**Request:**
```bash
curl -X POST https://YOUR-API-URL/papers \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "paperName": "Test Paper - Manual Test",
    "authors": ["Author A", "Author B"],
    "paperType": "research"
  }'
```

**Expected Response:**
```json
{
  "paperId": "abc-123-def",
  "uploadUrl": {
    "url": "https://...",
    "fields": {...}
  }
}
```

**Schema Fields Created:**
- ✅ `paperId` - Generated UUID
- ✅ `name` - From paperName
- ✅ `authors` - List of authors
- ✅ `s3Uri` - S3 location
- ✅ `uploadedAt` - ISO8601 timestamp
- ✅ `published` - Set to false

---

### 2. List All Papers (GET /papers)

**Request:**
```bash
curl -X GET https://YOUR-API-URL/papers \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**Expected Response:**
```json
{
  "papers": [
    {
      "PK": "PAPER#abc123",
      "SK": "METADATA",
      "paperId": "abc123",
      "name": "Paper Title",
      "authors": ["Author A"],
      "s3Uri": "s3://...",
      "uploadedAt": "2024-01-15T10:30:00Z",
      "published": false
    }
  ]
}
```

**Verify:**
- ✅ Returns array of papers
- ✅ Each paper has required schema fields
- ✅ Filters only METADATA items

---

### 3. Get Paper by ID (GET /papers/{paperId})

**Request:**
```bash
curl -X GET https://YOUR-API-URL/papers/abc123 \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**Expected Response:**
```json
{
  "PK": "PAPER#abc123",
  "SK": "METADATA",
  "paperId": "abc123",
  "name": "Paper Title",
  "authors": ["Author A", "Author B"],
  "s3Uri": "s3://bucket/papers/abc123/paper.pdf",
  "uploadedAt": "2024-01-15T10:30:00Z",
  "published": false
}
```

**Verify:**
- ✅ Returns single paper object
- ✅ All schema fields present
- ✅ 404 if paper doesn't exist

---

### 4. Update Paper (PUT /papers/{paperId})

#### Test 4a: Update Multiple Fields

**Request:**
```bash
curl -X PUT https://YOUR-API-URL/papers/abc123 \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "s3MarkdownUri": "s3://bucket/papers/abc123.md",
    "s3ReportReviewUri": "s3://bucket/reports/abc123-review.md",
    "overallRating": 4,
    "published": true
  }'
```

**Expected Response:**
```json
{
  "message": "Paper updated successfully",
  "paperId": "abc123",
  "updatedFields": ["s3MarkdownUri", "s3ReportReviewUri", "overallRating", "published"],
  "paper": {
    "PK": "PAPER#abc123",
    "SK": "METADATA",
    "paperId": "abc123",
    "name": "Paper Title",
    "authors": ["Author A"],
    "s3Uri": "s3://...",
    "s3MarkdownUri": "s3://bucket/papers/abc123.md",
    "uploadedAt": "2024-01-15T10:30:00Z",
    "s3ReportReviewUri": "s3://bucket/reports/abc123-review.md",
    "overallRating": 4,
    "published": true,
    "GSI1PK": "RATING",
    "GSI1SK": "4#2024-01-15T10:30:00Z"
  }
}
```

**Verify:**
- ✅ `s3MarkdownUri` updated
- ✅ `s3ReportReviewUri` updated
- ✅ `overallRating` updated
- ✅ `published` updated to boolean true
- ✅ `GSI1PK` and `GSI1SK` automatically set

#### Test 4b: Update Only Published Field

**Request:**
```bash
curl -X PUT https://YOUR-API-URL/papers/abc123 \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "published": true
  }'
```

**Expected Response:**
```json
{
  "message": "Paper updated successfully",
  "paperId": "abc123",
  "updatedFields": ["published"],
  "paper": {
    ...
    "published": true
  }
}
```

**Verify:**
- ✅ Only `published` field updated
- ✅ Other fields unchanged
- ✅ Boolean type preserved

#### Test 4c: Update Rating (GSI Update)

**Request:**
```bash
curl -X PUT https://YOUR-API-URL/papers/abc123 \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "overallRating": 5
  }'
```

**Expected Response:**
```json
{
  "message": "Paper updated successfully",
  "paperId": "abc123",
  "updatedFields": ["overallRating"],
  "paper": {
    ...
    "overallRating": 5,
    "GSI1PK": "RATING",
    "GSI1SK": "5#2024-01-15T10:30:00Z"
  }
}
```

**Verify:**
- ✅ `overallRating` updated
- ✅ `GSI1SK` automatically updated with new rating
- ✅ GSI maintains sort order

---

### 5. Download Paper (GET /papers/{paperId}/download)

**Request:**
```bash
curl -X GET https://YOUR-API-URL/papers/abc123/download \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**Expected Response:**
```json
{
  "downloadUrl": "https://bucket.s3.amazonaws.com/papers/abc123/paper.pdf?X-Amz-Algorithm=..."
}
```

**Verify:**
- ✅ Returns presigned S3 URL
- ✅ URL is valid for 5 minutes
- ✅ Can download PDF from URL

---

## Schema Validation Checklist

After running all tests, verify these schema fields exist:

### Required Fields (Created on Upload)
- [ ] `PK` = "PAPER#<paperId>"
- [ ] `SK` = "METADATA"
- [ ] `paperId` (String)
- [ ] `name` (String)
- [ ] `authors` (List<String>)
- [ ] `s3Uri` (String)
- [ ] `uploadedAt` (String ISO8601)
- [ ] `published` (Boolean) - defaults to false

### Optional Fields (Added via Update)
- [ ] `s3MarkdownUri` (String)
- [ ] `s3ReportReviewUri` (String)
- [ ] `overallRating` (Number 1-5)
- [ ] `GSI1PK` = "RATING" (when rating set)
- [ ] `GSI1SK` = "<rating>#<uploadedAt>" (when rating set)

### Custom Fields (Can be added dynamically)
- [ ] Any additional fields via update API

---

## Automated Test Script

For comprehensive testing, use the automated script:

```bash
# Install requests library
pip install requests

# Run tests
python3 test_all_apis.py <API_URL> <AUTH_TOKEN>
```

Example:
```bash
python3 test_all_apis.py \
  https://abc123.execute-api.us-west-2.amazonaws.com/prod \
  eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9...
```

---

## Common Issues

### 1. 401 Unauthorized
- Check your Cognito token is valid
- Token expires after 1 hour
- Get a new token from Cognito

### 2. 404 Not Found
- Verify paper ID exists
- Check API URL is correct
- Ensure paper was created successfully

### 3. 400 Bad Request
- Check request body JSON is valid
- Verify required fields are present
- Check field types match schema

### 4. 500 Internal Server Error
- Check Lambda logs in CloudWatch
- Verify DynamoDB table exists
- Check IAM permissions

---

## Query GSI1 (Rating Index)

To test the GSI1 index for querying by rating:

```bash
aws dynamodb query \
  --table-name PaperReviewTable \
  --index-name GSI1 \
  --key-condition-expression "GSI1PK = :pk AND begins_with(GSI1SK, :rating)" \
  --expression-attribute-values '{":pk":{"S":"RATING"},":rating":{"S":"4"}}'
```

This returns all papers with rating 4, sorted by upload date.
