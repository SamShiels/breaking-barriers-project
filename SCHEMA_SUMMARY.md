# Paper Review Table Schema Summary

## Table Structure

**Table Name:** `PaperReviewTable`

### Keys
- **Partition Key (PK):** `PAPER#<paperId>`
- **Sort Key (SK):** `METADATA`

### Global Secondary Index (GSI1)
- **Index Name:** `GSI1`
- **Partition Key (GSI1PK):** `RATING`
- **Sort Key (GSI1SK):** `<overallRating>#<uploadedAt>`

## Attributes

| Attribute | Type | Description |
|-----------|------|-------------|
| `paperId` | String | Unique paper identifier |
| `name` | String | Paper title |
| `authors` | List<String> | List of author names |
| `s3Uri` | String | S3 location of PDF file |
| `s3MarkdownUri` | String | S3 location of markdown version |
| `uploadedAt` | String (ISO8601) | Upload timestamp |
| `s3ReportReviewUri` | String | S3 location of review report |
| `overallRating` | Number | Overall rating (1-5) |
| `published` | Boolean | Publication status |

## Example Item

```json
{
  "PK": "PAPER#abc123",
  "SK": "METADATA",
  "paperId": "abc123",
  "name": "Effects of Treatment X on Dementia",
  "authors": ["Smith J", "Doe A"],
  "s3Uri": "s3://bucket/papers/abc123.pdf",
  "s3MarkdownUri": "s3://bucket/papers/abc123.md",
  "uploadedAt": "2024-01-15T10:30:00Z",
  "s3ReportReviewUri": "s3://bucket/reviews/abc123-review.md",
  "overallRating": 2,
  "published": false,
  "GSI1PK": "RATING",
  "GSI1SK": "2#2024-01-15T10:30:00Z"
}
```

## Access Patterns

### 1. Get Paper by ID
- **Query:** `PK = PAPER#<paperId>, SK = METADATA`
- **Use Case:** Retrieve a specific paper's details
- **API:** `GET /papers/{paperId}`

### 2. Get Papers by Rating (Sorted)
- **Index:** GSI1
- **Query:** `GSI1PK = RATING, GSI1SK between <minRating> and <maxRating>`
- **Use Case:** List papers filtered by rating range, sorted by rating and upload date
- **Example:** Get all papers with rating 3-5

## API Endpoints

### List All Papers
```
GET /papers
```
Returns all papers with METADATA

### Get Paper by ID
```
GET /papers/{paperId}
```
Returns specific paper details

### Upload Paper
```
POST /papers
Body: {
  "paperName": "string",
  "authors": ["string"],
  "paperType": "string"
}
```
Creates presigned URL and DynamoDB entry

### Update Paper
```
PUT /papers/{paperId}
Body: {
  "s3MarkdownUri": "string",
  "s3ReportReviewUri": "string",
  "overallRating": number,
  "published": boolean,
  // ... any other fields
}
```
Updates any fields dynamically

### Download Paper
```
GET /papers/{paperId}/download
```
Returns presigned download URL

## Implementation Files

### CDK Infrastructure
- **File:** `infra/stacks/infra_stack.py`
- **Table Definition:** Lines 57-95 (with schema documentation)
- **GSI Definition:** Included in table definition

### Lambda Functions

#### 1. Upload Paper
- **File:** `infra/lambda/upload_paper/index.py`
- **Creates:** Initial paper entry with PK, SK, paperId, name, authors, s3Uri, uploadedAt, published=false

#### 2. List Papers
- **File:** `infra/lambda/list_papers/index.py`
- **Queries:** Scans for items with `PK begins_with "PAPER#"` and `SK = "METADATA"`

#### 3. Update Paper
- **File:** `infra/lambda/update_paper/index.py`
- **Updates:** Any fields dynamically (except PK, SK, paperId)
- **Special:** Auto-updates GSI1SK when overallRating changes

#### 4. Get Paper
- **File:** `infra/lambda/get_paper/index.py`
- **Queries:** Direct get by PK and SK

#### 5. Download Paper
- **File:** `infra/lambda/download_paper/index.py`
- **Returns:** Presigned S3 download URL

### Test Scripts

#### Add Dummy Data
- **File:** `add_dummy_papers.py`
- **Creates:** 5 sample papers with all schema fields

#### Test Update API
- **File:** `test_update_paper.py`
- **Shows:** Example requests for updating papers

## Notes

1. **Dynamic Updates:** The update_paper Lambda accepts ANY field in the request body (except reserved fields: PK, SK, paperId)

2. **GSI Maintenance:** When `overallRating` is updated, the Lambda automatically updates `GSI1PK` and `GSI1SK` to maintain the rating index

3. **Schema Flexibility:** DynamoDB is schema-less for non-key attributes, so you can add new fields at runtime without schema changes

4. **Reserved Fields:** PK, SK, and paperId cannot be updated through the API for data integrity

5. **Boolean Type:** The `published` field is a proper boolean (true/false), not a string
