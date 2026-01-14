#!/usr/bin/env python3
"""
Test script for update_paper Lambda function with new simplified schema
Usage: python3 test_update_paper.py
"""

import json

# Example request body for updating a paper
# Note: paperId comes from the URL path, not the body
# You can now update ANY field dynamically!

# Example: Full update with new schema fields
example_update_request = {
    "s3MarkdownUri": "s3://bucket/papers/abc123.md",
    "s3ReportReviewUri": "s3://bucket/reports/abc123-review.pdf",
    "overallRating": 4,
    "published": True
}

# Example: Update only specific fields
partial_update_request = {
    "overallRating": 5,
    "published": True
}

# Example: Update only markdown URI
markdown_only_update = {
    "s3MarkdownUri": "s3://bucket/papers/abc123-v2.md"
}

# Example: Publish a paper
publish_paper_request = {
    "published": True
}

# Example: Update review report URI
review_report_update = {
    "s3ReportReviewUri": "s3://bucket/reports/abc123-final-review.pdf",
    "overallRating": 5
}

# Example: Update multiple custom fields
custom_fields_update = {
    "published": True,
    "reviewedBy": "Dr. Smith",
    "reviewDate": "2024-01-15T10:30:00Z",
    "status": "approved"
}

print("=" * 80)
print("UPDATE PAPER API - Example Requests (New Simplified Schema)")
print("=" * 80)

print("\n1. Full Update (new schema fields):")
print("-" * 80)
print(json.dumps(example_update_request, indent=2))

print("\n\n2. Partial Update (rating and published status):")
print("-" * 80)
print(json.dumps(partial_update_request, indent=2))

print("\n\n3. Single Field Update (markdown URI only):")
print("-" * 80)
print(json.dumps(markdown_only_update, indent=2))

print("\n\n4. Publish Paper (update published field):")
print("-" * 80)
print(json.dumps(publish_paper_request, indent=2))

print("\n\n5. Update Review Report:")
print("-" * 80)
print(json.dumps(review_report_update, indent=2))

print("\n\n6. Update Multiple Custom Fields:")
print("-" * 80)
print(json.dumps(custom_fields_update, indent=2))

print("\n\n" + "=" * 80)
print("API Endpoint: PUT /papers/{paperId}")
print("=" * 80)

print("\nNew Schema Fields:")
print("  - paperId (String): Unique paper identifier")
print("  - name (String): Paper title")
print("  - authors (List<String>): List of author names")
print("  - s3Uri (String): S3 location of PDF file")
print("  - s3MarkdownUri (String): S3 location of markdown version")
print("  - uploadedAt (String): ISO8601 timestamp")
print("  - s3ReportReviewUri (String): S3 location of review report")
print("  - overallRating (Number): Overall rating 1-5")
print("  - published (Boolean): Publication status")

print("\nUpdatable Fields:")
print("  - ANY field you pass in the body will be updated!")
print("  - Common fields: s3MarkdownUri, s3ReportReviewUri, overallRating, published")
print("  - Custom fields: status, reviewedBy, reviewDate, etc.")
print("  - Reserved fields (cannot update): PK, SK, paperId")

print("\nNotes:")
print("  - paperId comes from the URL path: /papers/{paperId}")
print("  - Do NOT include paperId in the request body")
print("  - Pass ANY fields you want to update in the body")
print("  - When overallRating is updated, GSI1SK is automatically updated")
print("  - Returns the complete updated paper object")

print("\n" + "=" * 80)

# Example curl command
print("\nExample curl command:")
print("-" * 80)
curl_command = f"""curl -X PUT https://your-api-id.execute-api.region.amazonaws.com/prod/papers/abc123 \\
  -H "Authorization: Bearer YOUR_TOKEN" \\
  -H "Content-Type: application/json" \\
  -d '{json.dumps(publish_paper_request)}'"""
print(curl_command)
print("\n" + "=" * 80)
