import json
import boto3
import os
import uuid

s3_client = boto3.client('s3')

def handler(event, context):
    bucket_name = os.environ['BUCKET_NAME']
    document_id = str(uuid.uuid4())
    object_key = f"{document_id}.pdf"
    
    presigned_url = s3_client.generate_presigned_url(
        'put_object',
        Params={
            'Bucket': bucket_name,
            'Key': object_key,
            'ContentType': 'application/pdf'
        },
        ExpiresIn=180
    )
    
    return {
        'statusCode': 200,
        'headers': {
            'Access-Control-Allow-Origin': '*',
            'Access-Control-Allow-Headers': '*',
            'Access-Control-Allow-Methods': 'GET,OPTIONS'
        },
        'body': json.dumps({
            'uploadUrl': presigned_url,
            'documentId': document_id
        })
    }
