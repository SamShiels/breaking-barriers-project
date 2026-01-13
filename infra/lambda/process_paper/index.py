import json
import boto3
from io import BytesIO
import PyPDF2
import os

region = os.environ.get('AWS_REGION', 'us-west-2')

s3_client = boto3.client('s3', region_name=region)
textract_client = boto3.client('textract', region_name=region)
bedrock_runtime = boto3.client('bedrock-runtime', region_name=region)
bedrock_agent_runtime = boto3.client('bedrock-agent-runtime', region_name=region)

def extract_text_from_pdf(bucket, key):
    """Extract text from PDF using Textract"""
    response = textract_client.start_document_text_detection(
        DocumentLocation={'S3Object': {'Bucket': bucket, 'Name': key}}
    )
    job_id = response['JobId']
    
    # Wait for job completion
    while True:
        result = textract_client.get_document_text_detection(JobId=job_id)
        status = result['JobStatus']
        if status in ['SUCCEEDED', 'FAILED']:
            break
    
    if status == 'SUCCEEDED':
        text = ''
        for block in result['Blocks']:
            if block['BlockType'] == 'LINE':
                text += block['Text'] + '\n'
        return text
    return None

def call_bedrock(prompt, text):
    """Call Bedrock LLM"""
    body = json.dumps({
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": 4096,
        "messages": [{
            "role": "user",
            "content": f"{prompt}\n\nDocument:\n{text}"
        }]
    })
    
    response = bedrock_runtime.invoke_model(
        modelId='anthropic.claude-3-sonnet-20240229-v1:0',
        body=body
    )
    
    result = json.loads(response['body'].read())
    return result['content'][0]['text']

def perform_rag(query, knowledge_base_id):
    """Perform RAG using Bedrock Knowledge Base"""
    response = bedrock_agent_runtime.retrieve_and_generate(
        input={'text': query},
        retrieveAndGenerateConfiguration={
            'type': 'KNOWLEDGE_BASE',
            'knowledgeBaseConfiguration': {
                'knowledgeBaseId': knowledge_base_id,
                'modelArn': 'arn:aws:bedrock:us-east-1::foundation-model/anthropic.claude-3-sonnet-20240229-v1:0'
            }
        }
    )
    return response['output']['text']

def handler(event, context):
    bucket = event['bucket']
    key = event['key']
    operation = event.get('operation', 'extract')
    
    try:
        if operation == 'extract':
            text = extract_text_from_pdf(bucket, key)
            return {'statusCode': 200, 'text': text}
        
        elif operation == 'bedrock':
            text = event.get('text', '')
            prompt = event.get('prompt', 'Summarize this document:')
            result = call_bedrock(prompt, text)
            return {'statusCode': 200, 'result': result}
        
        elif operation == 'rag':
            query = event.get('query', '')
            kb_id = event.get('knowledge_base_id')
            result = perform_rag(query, kb_id)
            return {'statusCode': 200, 'result': result}
        
        else:
            return {'statusCode': 400, 'error': 'Invalid operation'}
    
    except Exception as e:
        return {'statusCode': 500, 'error': str(e)}
