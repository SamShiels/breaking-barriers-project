import json
import boto3
import os
import uuid
from datetime import datetime
from botocore.config import Config

REGION = os.environ.get('AWS_REGION', 'us-west-2')

dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table(os.environ['TABLE_NAME'])
s3_client = boto3.client(
    's3',
    region_name=REGION,
    config=Config(signature_version='s3v4', s3={'addressing_style': 'virtual'})
)

def get_user_id(event):
    return event.get('requestContext', {}).get('authorizer', {}).get('claims', {}).get('sub', '')

def handler(event, context):
    headers = {
        'Content-Type': 'application/json',
        'Access-Control-Allow-Origin': '*',
        'Access-Control-Allow-Headers': '*',
        'Access-Control-Allow-Methods': 'GET,OPTIONS'
    }
    
    try:
        body = json.loads(event.get('body', '{}'))
        user_id = get_user_id(event)
        paper_name = body.get('paperName', '')
        authors = body.get('authors', [])
        paperType = body.get('paperType', '')
        
        bucket_name = os.environ['BUCKET_NAME']
        paper_id = str(uuid.uuid4())
        s3_key = f"papers/{paper_id}/paper.pdf"
        
        # Generate presigned POST
        presigned_post = s3_client.generate_presigned_post(
            Bucket=bucket_name,
            Key=s3_key,
            Fields={"Content-Type": "application/pdf"},
            Conditions=[
                {"Content-Type": "application/pdf"},
                ["content-length-range", 1, 52428800]  # 50MB max
            ],
            ExpiresIn=180
        )
        
        # Create DynamoDB entry
        item = {
            'PK': f'PAPER#{paper_id}',
            'SK': 'METADATA',
            'paperId': paper_id,
            'name': paper_name,
            'authors': authors,
            'paperType': paperType,
            's3Uri': f's3://{bucket_name}/{s3_key}',
            'uploadedAt': datetime.now().isoformat() + 'Z',
            'uploadedBy': user_id,
            'published': False
        }
        table.put_item(Item=item)
        
        return {
            'statusCode': 200,
            'headers': headers,
            'body': json.dumps({
                'paperId': paper_id,
                'uploadUrl': presigned_post
            })
        }
    except Exception as e:
        return {
            'statusCode': 500,
            'headers': headers,
            'body': json.dumps({'error': str(e)})
        }
