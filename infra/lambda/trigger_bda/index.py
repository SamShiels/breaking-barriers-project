import json
import boto3
import time
import os
from pathlib import Path

region = os.environ.get('AWS_REGION', 'us-west-2')
bucket = os.environ.get('BUCKET_NAME')

bda_runtime = boto3.client('bedrock-data-automation-runtime', region_name=region)
s3 = boto3.client('s3', region_name=region)

def handler(event, context):
    """Lambda handler for BDA processing"""
    try:
        # Extract S3 info from event
        input_bucket = event.get('bucket', bucket)
        input_key = event['key']
        
        account_id = context.invoked_function_arn.split(':')[4]
        filename = Path(input_key).stem
        
        input_s3_path = f's3://{input_bucket}/{input_key}'
        bda_output = f's3://{input_bucket}/bda/output'
        
        # Invoke BDA
        response = bda_runtime.invoke_data_automation_async(
            inputConfiguration={'s3Uri': input_s3_path},
            outputConfiguration={'s3Uri': bda_output},
            dataAutomationProfileArn=f'arn:aws:bedrock:{region}:{account_id}:data-automation-profile/us.data-automation-v1',
            dataAutomationConfiguration={
                'dataAutomationProjectArn': f'arn:aws:bedrock:{region}:aws:data-automation-project/public-default'
            }
        )
        
        invocation_arn = response['invocationArn']
        job_id = invocation_arn.split('/')[-1]
        
        # Wait for completion
        while True:
            status = bda_runtime.get_data_automation_status(invocationArn=invocation_arn)
            if status['status'] in ['Success', 'Failed']:
                break
            time.sleep(10)
        
        if status['status'] != 'Success':
            return {'statusCode': 500, 'error': f"Job failed: {status}"}
        
        # Extract results
        prefix = f'bda/output/{job_id}'
        results = {}
        paginator = s3.get_paginator('list_objects_v2')
        for page in paginator.paginate(Bucket=input_bucket, Prefix=prefix):
            for obj in page.get('Contents', []):
                if 'standard_output' in obj['Key'] and obj['Key'].endswith('result.json'):
                    response = s3.get_object(Bucket=input_bucket, Key=obj['Key'])
                    data = json.loads(response['Body'].read())
                    
                    parts = obj['Key'].split('/')
                    folder = parts[parts.index('standard_output') + 1]
                    results[folder] = {
                        "metadata": data["metadata"],
                        "pages": {
                            page["page_index"]: page["representation"]["markdown"]
                            for page in data["pages"]
                        }
                    }
        
        # Save final output
        s3.put_object(
            Bucket=input_bucket,
            Key=f'processed/{filename}.json',
            Body=json.dumps(results, indent=2),
            ContentType='application/json'
        )
        
        return {'statusCode': 200, 'job_id': job_id, 'results': results}
    
    except Exception as e:
        return {'statusCode': 500, 'error': str(e)}
