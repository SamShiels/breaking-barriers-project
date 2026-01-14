import json
import boto3
import os
from decimal import Decimal

dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table(os.environ['TABLE_NAME'])

class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        return super(DecimalEncoder, self).default(obj)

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
        
        if not paper:
            return {
                'statusCode': 404,
                'headers': headers,
                'body': json.dumps({'error': 'Paper not found'})
            }
        
        return {
            'statusCode': 200,
            'headers': headers,
            'body': json.dumps(paper, cls=DecimalEncoder)
        }
    
    except Exception as e:
        return {
            'statusCode': 500,
            'headers': headers,
            'body': json.dumps({'error': str(e)})
        }
