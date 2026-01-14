#!/usr/bin/env python3
"""
Script to add dummy papers data to DynamoDB table
Usage: python3 add_dummy_papers.py [table-name]
"""

import boto3
import sys

def get_table_name():
    """Get table name from CloudFormation outputs or command line"""
    if len(sys.argv) > 1:
        return sys.argv[1]
    
    # Try to get from CloudFormation
    try:
        cf = boto3.client('cloudformation')
        stacks = cf.describe_stacks()
        for stack in stacks['Stacks']:
            if 'InfraStack' in stack['StackName'] or 'CognitoStack' in stack['StackName']:
                for output in stack.get('Outputs', []):
                    if output['OutputKey'] == 'PaperTableName':
                        return output['OutputValue']
    except Exception as e:
        print(f"Could not auto-detect table name: {e}")
    
    return None

def add_dummy_data(table_name):
    """Add dummy papers to the table using simplified schema"""
    dynamodb = boto3.resource('dynamodb')
    table = dynamodb.Table(table_name)
    
    print(f"\n📝 Adding dummy papers to table: {table_name}\n")
    print("=" * 80)
    
    # Create dummy papers following the new simplified schema
    dummy_papers = [
        {
            'PK': 'PAPER#abc123',
            'SK': 'METADATA',
            'paperId': 'abc123',
            'name': 'Effects of Treatment X on Dementia',
            'authors': ['Smith J', 'Doe A'],
            's3Uri': 's3://bucket/papers/abc123.pdf',
            's3MarkdownUri': 's3://bucket/papers/abc123.md',
            'uploadedAt': '2024-01-15T10:30:00Z',
            's3ReportReviewUri': 's3://bucket/reports/abc123-review.pdf',
            'overallRating': 2,
            'published': False,
            'GSI1PK': 'RATING',
            'GSI1SK': '2#2024-01-15T10:30:00Z'
        },
        {
            'PK': 'PAPER#def456',
            'SK': 'METADATA',
            'paperId': 'def456',
            'name': 'Machine Learning Applications in Clinical Trials',
            'authors': ['Johnson M', 'Williams R'],
            's3Uri': 's3://bucket/papers/def456.pdf',
            's3MarkdownUri': 's3://bucket/papers/def456.md',
            'uploadedAt': '2024-02-20T14:15:00Z',
            's3ReportReviewUri': 's3://bucket/reports/def456-review.pdf',
            'overallRating': 4,
            'published': True,
            'GSI1PK': 'RATING',
            'GSI1SK': '4#2024-02-20T14:15:00Z'
        },
        {
            'PK': 'PAPER#ghi789',
            'SK': 'METADATA',
            'paperId': 'ghi789',
            'name': 'Novel Biomarkers for Early Disease Detection',
            'authors': ['Chen L', 'Kumar P', 'Anderson K'],
            's3Uri': 's3://bucket/papers/ghi789.pdf',
            's3MarkdownUri': 's3://bucket/papers/ghi789.md',
            'uploadedAt': '2024-03-10T09:45:00Z',
            's3ReportReviewUri': 's3://bucket/reports/ghi789-review.pdf',
            'overallRating': 3,
            'published': True,
            'GSI1PK': 'RATING',
            'GSI1SK': '3#2024-03-10T09:45:00Z'
        },
        {
            'PK': 'PAPER#jkl012',
            'SK': 'METADATA',
            'paperId': 'jkl012',
            'name': 'Comparative Analysis of Treatment Protocols',
            'authors': ['Brown T', 'Davis S'],
            's3Uri': 's3://bucket/papers/jkl012.pdf',
            's3MarkdownUri': 's3://bucket/papers/jkl012.md',
            'uploadedAt': '2024-04-05T16:20:00Z',
            's3ReportReviewUri': 's3://bucket/reports/jkl012-review.pdf',
            'overallRating': 5,
            'published': True,
            'GSI1PK': 'RATING',
            'GSI1SK': '5#2024-04-05T16:20:00Z'
        },
        {
            'PK': 'PAPER#mno345',
            'SK': 'METADATA',
            'paperId': 'mno345',
            'name': 'Patient Outcomes in Long-term Care Settings',
            'authors': ['Garcia M'],
            's3Uri': 's3://bucket/papers/mno345.pdf',
            's3MarkdownUri': 's3://bucket/papers/mno345.md',
            'uploadedAt': '2024-05-12T11:00:00Z',
            's3ReportReviewUri': 's3://bucket/reports/mno345-review.pdf',
            'overallRating': 1,
            'published': False,
            'GSI1PK': 'RATING',
            'GSI1SK': '1#2024-05-12T11:00:00Z'
        }
    ]
    
    try:
        # Add items to table
        for i, paper in enumerate(dummy_papers, 1):
            table.put_item(Item=paper)
            status = "Published" if paper['published'] else "Draft"
            print(f"✅ Added paper {i}: {paper['name']} (Rating: {paper['overallRating']}, Status: {status})")
        
        print("\n" + "=" * 80)
        print(f"\n🎉 Successfully added {len(dummy_papers)} dummy papers to the table!")
        print(f"\nSchema includes:")
        print(f"  - paperId, name, authors")
        print(f"  - s3Uri, s3MarkdownUri, s3ReportReviewUri")
        print(f"  - uploadedAt, overallRating, published")
        print(f"\nYou can now view them using:")
        print(f"  python3 view_papers_table.py {table_name}")
        print(f"\nOr call your API endpoint:")
        print(f"  GET /papers")
        
    except Exception as e:
        print(f"❌ Error adding dummy data: {e}")
        sys.exit(1)

def main():
    table_name = get_table_name()
    
    if not table_name:
        print("Usage: python3 add_dummy_papers.py [table-name]")
        print("\nOr deploy your stack first to auto-detect the table name")
        sys.exit(1)
    
    add_dummy_data(table_name)

if __name__ == "__main__":
    main()
