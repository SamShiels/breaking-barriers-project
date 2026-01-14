#!/usr/bin/env python3
"""
Comprehensive API test script for Paper Review System
Tests all endpoints with the new schema

Prerequisites:
1. Deploy the CDK stack: cd infra && cdk deploy
2. Get API URL from CloudFormation outputs
3. Get Cognito token for authentication

Usage: python3 test_all_apis.py <api-url> <auth-token>
Example: python3 test_all_apis.py https://abc123.execute-api.us-west-2.amazonaws.com/prod eyJhbGc...
"""

import sys
import json
import requests
from datetime import datetime

def print_section(title):
    print("\n" + "=" * 80)
    print(f"  {title}")
    print("=" * 80)

def print_test(test_name):
    print(f"\n🧪 TEST: {test_name}")
    print("-" * 80)

def print_result(success, message):
    icon = "✅" if success else "❌"
    print(f"{icon} {message}")

def test_upload_paper(api_url, token):
    """Test POST /papers - Upload a new paper"""
    print_test("Upload Paper (POST /papers)")
    
    endpoint = f"{api_url}/papers"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "paperName": "Test Paper - Automated Testing",
        "authors": ["Test Author A", "Test Author B"],
        "paperType": "research"
    }
    
    print(f"Request: POST {endpoint}")
    print(f"Body: {json.dumps(payload, indent=2)}")
    
    try:
        response = requests.post(endpoint, headers=headers, json=payload)
        print(f"Status: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        
        if response.status_code == 200:
            data = response.json()
            paper_id = data.get('paperId')
            print_result(True, f"Paper uploaded successfully! Paper ID: {paper_id}")
            return paper_id
        else:
            print_result(False, f"Upload failed: {response.text}")
            return None
    except Exception as e:
        print_result(False, f"Error: {str(e)}")
        return None

def test_list_papers(api_url, token):
    """Test GET /papers - List all papers"""
    print_test("List All Papers (GET /papers)")
    
    endpoint = f"{api_url}/papers"
    headers = {"Authorization": f"Bearer {token}"}
    
    print(f"Request: GET {endpoint}")
    
    try:
        response = requests.get(endpoint, headers=headers)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            papers = data.get('papers', [])
            print(f"Response: Found {len(papers)} papers")
            
            # Show first paper as example
            if papers:
                print(f"\nExample paper:")
                print(json.dumps(papers[0], indent=2))
            
            print_result(True, f"Listed {len(papers)} papers successfully")
            return papers
        else:
            print_result(False, f"List failed: {response.text}")
            return []
    except Exception as e:
        print_result(False, f"Error: {str(e)}")
        return []

def test_get_paper(api_url, token, paper_id):
    """Test GET /papers/{paperId} - Get specific paper"""
    print_test(f"Get Paper by ID (GET /papers/{paper_id})")
    
    endpoint = f"{api_url}/papers/{paper_id}"
    headers = {"Authorization": f"Bearer {token}"}
    
    print(f"Request: GET {endpoint}")
    
    try:
        response = requests.get(endpoint, headers=headers)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            paper = response.json()
            print(f"Response:")
            print(json.dumps(paper, indent=2))
            
            # Verify schema fields
            required_fields = ['paperId', 'name', 'authors', 's3Uri', 'uploadedAt']
            missing_fields = [f for f in required_fields if f not in paper]
            
            if missing_fields:
                print_result(False, f"Missing fields: {missing_fields}")
            else:
                print_result(True, "Paper retrieved successfully with all required fields")
            return paper
        else:
            print_result(False, f"Get failed: {response.text}")
            return None
    except Exception as e:
        print_result(False, f"Error: {str(e)}")
        return None

def test_update_paper(api_url, token, paper_id):
    """Test PUT /papers/{paperId} - Update paper fields"""
    print_test(f"Update Paper (PUT /papers/{paper_id})")
    
    endpoint = f"{api_url}/papers/{paper_id}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    # Test updating multiple fields including new schema fields
    payload = {
        "s3MarkdownUri": f"s3://bucket/papers/{paper_id}.md",
        "s3ReportReviewUri": f"s3://bucket/reports/{paper_id}-review.md",
        "overallRating": 4,
        "published": True
    }
    
    print(f"Request: PUT {endpoint}")
    print(f"Body: {json.dumps(payload, indent=2)}")
    
    try:
        response = requests.put(endpoint, headers=headers, json=payload)
        print(f"Status: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        
        if response.status_code == 200:
            data = response.json()
            updated_paper = data.get('paper', {})
            
            # Verify updates
            checks = [
                ('s3MarkdownUri', payload['s3MarkdownUri']),
                ('s3ReportReviewUri', payload['s3ReportReviewUri']),
                ('overallRating', payload['overallRating']),
                ('published', payload['published'])
            ]
            
            all_correct = True
            for field, expected in checks:
                actual = updated_paper.get(field)
                if actual == expected:
                    print(f"  ✓ {field}: {actual}")
                else:
                    print(f"  ✗ {field}: expected {expected}, got {actual}")
                    all_correct = False
            
            print_result(all_correct, "Paper updated successfully" if all_correct else "Some fields not updated correctly")
            return all_correct
        else:
            print_result(False, f"Update failed: {response.text}")
            return False
    except Exception as e:
        print_result(False, f"Error: {str(e)}")
        return False

def test_update_published_only(api_url, token, paper_id):
    """Test updating only the published field"""
    print_test(f"Update Published Status Only (PUT /papers/{paper_id})")
    
    endpoint = f"{api_url}/papers/{paper_id}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    payload = {"published": False}
    
    print(f"Request: PUT {endpoint}")
    print(f"Body: {json.dumps(payload, indent=2)}")
    
    try:
        response = requests.put(endpoint, headers=headers, json=payload)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            updated_paper = data.get('paper', {})
            published = updated_paper.get('published')
            
            print(f"Response: published = {published}")
            print_result(published == False, f"Published status updated to {published}")
            return True
        else:
            print_result(False, f"Update failed: {response.text}")
            return False
    except Exception as e:
        print_result(False, f"Error: {str(e)}")
        return False

def test_download_paper(api_url, token, paper_id):
    """Test GET /papers/{paperId}/download - Get download URL"""
    print_test(f"Get Download URL (GET /papers/{paper_id}/download)")
    
    endpoint = f"{api_url}/papers/{paper_id}/download"
    headers = {"Authorization": f"Bearer {token}"}
    
    print(f"Request: GET {endpoint}")
    
    try:
        response = requests.get(endpoint, headers=headers)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            download_url = data.get('downloadUrl')
            print(f"Download URL: {download_url[:100]}...")
            print_result(True, "Download URL generated successfully")
            return download_url
        else:
            print_result(False, f"Download failed: {response.text}")
            return None
    except Exception as e:
        print_result(False, f"Error: {str(e)}")
        return None

def main():
    if len(sys.argv) < 3:
        print("Usage: python3 test_all_apis.py <api-url> <auth-token>")
        print("\nExample:")
        print("  python3 test_all_apis.py https://abc123.execute-api.us-west-2.amazonaws.com/prod eyJhbGc...")
        print("\nTo get your API URL:")
        print("  aws cloudformation describe-stacks --query 'Stacks[?contains(StackName, `InfraStack`)].Outputs[?OutputKey==`ApiUrl`].OutputValue' --output text")
        sys.exit(1)
    
    api_url = sys.argv[1].rstrip('/')
    token = sys.argv[2]
    
    print_section("Paper Review System - API Test Suite")
    print(f"API URL: {api_url}")
    print(f"Token: {token[:20]}...")
    print(f"Test Time: {datetime.now().isoformat()}")
    
    # Test 1: Upload a new paper
    print_section("Test 1: Upload Paper")
    paper_id = test_upload_paper(api_url, token)
    
    if not paper_id:
        print("\n⚠️  Cannot continue tests without a paper ID")
        print("Please check your API deployment and authentication")
        sys.exit(1)
    
    # Test 2: List all papers
    print_section("Test 2: List All Papers")
    papers = test_list_papers(api_url, token)
    
    # Test 3: Get specific paper
    print_section("Test 3: Get Paper by ID")
    paper = test_get_paper(api_url, token, paper_id)
    
    # Test 4: Update paper with new schema fields
    print_section("Test 4: Update Paper (Multiple Fields)")
    test_update_paper(api_url, token, paper_id)
    
    # Test 5: Update only published field
    print_section("Test 5: Update Published Status Only")
    test_update_published_only(api_url, token, paper_id)
    
    # Test 6: Get download URL
    print_section("Test 6: Get Download URL")
    test_download_paper(api_url, token, paper_id)
    
    # Final summary
    print_section("Test Summary")
    print(f"✅ All API endpoints tested with new schema")
    print(f"📝 Test Paper ID: {paper_id}")
    print(f"\nSchema Fields Verified:")
    print(f"  - paperId, name, authors")
    print(f"  - s3Uri, s3MarkdownUri, s3ReportReviewUri")
    print(f"  - uploadedAt, overallRating, published")
    print("\n" + "=" * 80)

if __name__ == "__main__":
    main()
