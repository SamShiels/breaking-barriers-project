import json
import boto3
import os
from botocore.config import Config

REGION = os.environ.get('AWS_REGION', 'us-west-2')

dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table(os.environ['TABLE_NAME'])
s3_client = boto3.client(
    's3',
    region_name=REGION,
    config=Config(signature_version='s3v4', s3={'addressing_style': 'virtual'})
)

def handler(event, context):
    headers = {
        'Access-Control-Allow-Origin': '*',
        'Access-Control-Allow-Headers': '*',
        'Access-Control-Allow-Methods': 'GET,OPTIONS'
    }
    
    try:
        paper_id = event['pathParameters']['paperId']
        
        response = table.get_item(
            Key={
                'PK': f'PAPER#{paper_id}',
                'SK': 'METADATA'
            }
        )
        
        paper = response.get('Item')
        if not paper or 's3Uri' not in paper:
            return {
                'statusCode': 404,
                'headers': headers,
                'body': json.dumps({'error': 'Paper not found'})
            }
        
        s3_uri = paper['s3Uri']
        bucket = s3_uri.split('/')[2]
        key = '/'.join(s3_uri.split('/')[3:])
        
        presigned_url = s3_client.generate_presigned_url(
            'get_object',
            Params={'Bucket': bucket, 'Key': key},
            ExpiresIn=300
        )
        
        return {
            'statusCode': 200,
            'headers': headers,
            'body': json.dumps({'downloadUrl': presigned_url})
        }
    
    except Exception as e:
        return {
            'statusCode': 500,
            'headers': headers,
            'body': json.dumps({'error': str(e)})
        }
