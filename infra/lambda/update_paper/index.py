import json
import boto3
import os
from decimal import Decimal

dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table(os.environ['TABLE_NAME'])

class DecimalEncoder(json.JSONEncoder):
    """Helper class to convert DynamoDB Decimal types to JSON"""
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        return super(DecimalEncoder, self).default(obj)

def handler(event, context):
    """
    Update paper fields by paperId
    Updates: s3MarkdownUri, ratings, overallRating, reviewText, suggestedChanges
    """
    headers = {
        'Content-Type': 'application/json',
        'Access-Control-Allow-Origin': '*',
        'Access-Control-Allow-Headers': '*',
        'Access-Control-Allow-Methods': 'PUT,OPTIONS'
    }
    
    try:
        # Get paperId from path parameters
        path_parameters = event.get('pathParameters', {})
        paper_id = path_parameters.get('paperId')
        
        if not paper_id:
            return {
                'statusCode': 400,
                'headers': headers,
                'body': json.dumps({'error': 'paperId is required in path'})
            }
        
        # Parse request body
        body = json.loads(event.get('body', '{}'))
        
        # Build update expression dynamically based on provided fields
        update_expression_parts = []
        expression_attribute_names = {}
        expression_attribute_values = {}
        
        # Fields that can be updated
        updatable_fields = {
            's3MarkdownUri': 's3MarkdownUri',
            'ratings': 'ratings',
            'overallRating': 'overallRating',
            'reviewText': 'reviewText',
            'suggestedChanges': 'suggestedChanges'
        }
        
        for field_key, field_name in updatable_fields.items():
            if field_key in body:
                update_expression_parts.append(f'#{field_name} = :{field_name}')
                expression_attribute_names[f'#{field_name}'] = field_name
                expression_attribute_values[f':{field_name}'] = body[field_key]
        
        if not update_expression_parts:
            return {
                'statusCode': 400,
                'headers': headers,
                'body': json.dumps({
                    'error': 'No valid fields to update',
                    'validFields': list(updatable_fields.keys())
                })
            }
        
        # If overallRating is updated, also update GSI1SK
        if 'overallRating' in body:
            # Get current uploadedAt to construct GSI1SK
            response = table.get_item(
                Key={
                    'PK': f'PAPER#{paper_id}',
                    'SK': 'METADATA'
                }
            )
            
            if 'Item' not in response:
                return {
                    'statusCode': 404,
                    'headers': headers,
                    'body': json.dumps({'error': f'Paper with id {paper_id} not found'})
                }
            
            uploaded_at = response['Item'].get('uploadedAt', '')
            gsi1_sk = f"{body['overallRating']}#{uploaded_at}"
            
            update_expression_parts.append('#GSI1PK = :GSI1PK')
            update_expression_parts.append('#GSI1SK = :GSI1SK')
            expression_attribute_names['#GSI1PK'] = 'GSI1PK'
            expression_attribute_names['#GSI1SK'] = 'GSI1SK'
            expression_attribute_values[':GSI1PK'] = 'RATING'
            expression_attribute_values[':GSI1SK'] = gsi1_sk
        
        # Construct the update expression
        update_expression = 'SET ' + ', '.join(update_expression_parts)
        
        # Update the item
        response = table.update_item(
            Key={
                'PK': f'PAPER#{paper_id}',
                'SK': 'METADATA'
            },
            UpdateExpression=update_expression,
            ExpressionAttributeNames=expression_attribute_names,
            ExpressionAttributeValues=expression_attribute_values,
            ReturnValues='ALL_NEW'
        )
        
        return {
            'statusCode': 200,
            'headers': headers,
            'body': json.dumps({
                'message': 'Paper updated successfully',
                'paperId': paper_id,
                'updatedFields': list(updatable_fields.keys() & body.keys()),
                'paper': response['Attributes']
            }, cls=DecimalEncoder)
        }
    
    except Exception as e:
        print(f"Error updating paper: {str(e)}")
        return {
            'statusCode': 500,
            'headers': headers,
            'body': json.dumps({
                'error': 'Failed to update paper',
                'message': str(e)
            })
        }
