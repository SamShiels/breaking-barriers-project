import json
import boto3
import time
from pathlib import Path

def process_document_with_bda(bucket: str, input_s3_path: str, region: str, final_output_path: str) -> dict:
    """Process document with Bedrock Data Automation and return extracted results."""
    bda_runtime = boto3.client('bedrock-data-automation-runtime', region_name=region)
    s3 = boto3.client('s3', region_name=region)
    
    # Get account ID from STS
    sts = boto3.client('sts')
    account_id = sts.get_caller_identity()['Account']
    
    # Invoke BDA
    response = bda_runtime.invoke_data_automation_async(
        inputConfiguration={'s3Uri': input_s3_path},
        outputConfiguration={'s3Uri': final_output_path},
        dataAutomationProfileArn=f'arn:aws:bedrock:{region}:{account_id}:data-automation-profile/us.data-automation-v1',
        dataAutomationConfiguration={
            'dataAutomationProjectArn': f'arn:aws:bedrock:{region}:aws:data-automation-project/public-default'
        }
    )
    
    invocation_arn = response['invocationArn']
    job_id = invocation_arn.split('/')[-1]
    
    # Wait for completion
    max_iterations = 60
    for _ in range(max_iterations):
        status = bda_runtime.get_data_automation_status(invocationArn=invocation_arn)
        if status['status'] == 'Success':
            break
        elif status['status'] in ['ClientError', 'ServiceError']:
            raise Exception(f"BDA job failed: {status}")
        time.sleep(10)
    else:
        raise Exception("BDA job timed out")
    
    # Extract results
    prefix = f"{final_output_path.split(bucket)[1].strip('/')}/{job_id}"
    results = {}
    
    paginator = s3.get_paginator('list_objects_v2')
    for page in paginator.paginate(Bucket=bucket, Prefix=prefix):
        for obj in page.get('Contents', []):
            if 'standard_output' in obj['Key'] and obj['Key'].endswith('result.json'):
                response = s3.get_object(Bucket=bucket, Key=obj['Key'])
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
    
    return results
