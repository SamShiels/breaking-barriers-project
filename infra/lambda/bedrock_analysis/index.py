import json
import os
import boto3
from pathlib import Path
from bda_utils import process_document_with_bda
from bedrock_utils import invoke_bedrock
from helper_utils import save_dict_to_s3, parse_json_string, load_s3_text

dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table(os.environ['TABLE_NAME'])

METRICS_LIST = ['consort', 'strobe', 'arrive']
OUTPUT_STRUCTURE = "#IMPORTANT Your output must be a JSON only you must start with { and end with }"

def handler(event, context):
    """
    Lambda handler for paper analysis with BDA and Bedrock
    Supports both S3 event and direct invocation
    """
    try:
        # Handle S3 event trigger
        if 'Records' in event:
            record = event['Records'][0]
            bucket = record['s3']['bucket']['name']
            key = record['s3']['object']['key']
            
            # Extract paperId from key pattern: papers/{paperId}/paper.pdf
            parts = key.split('/')
            if len(parts) >= 2 and parts[0] == 'papers':
                paper_id = parts[1]
            else:
                raise ValueError(f"Invalid S3 key pattern: {key}")
            
            s3_input_path = f's3://{bucket}/{key}'
        else:
            # Direct invocation
            paper_id = event['paperId']
            s3_input_path = event['s3Uri']
            bucket = event.get('bucket', os.environ['BUCKET_NAME'])
        
        # Extract filename
        filename = Path(s3_input_path.replace('s3://', '').split('/', 1)[1]).stem
        s3_report_path = f's3://{bucket}/papers/{paper_id}/reports/paper_report.json'
        s3_markdown_path = f's3://{bucket}/papers/{paper_id}/markdown/paper.md'
        
        # Process document with BDA
        results = process_document_with_bda(
            bucket=bucket,
            input_s3_path=s3_input_path,
            region=os.environ.get('AWS_REGION', 'us-west-2'),
            final_output_path=f's3://{bucket}/papers/{paper_id}/bda_final'
        )
        
        # Save markdown
        markdown_content = "\n\n".join([
            f"## Page {page_idx}\n{content}"
            for page_idx, content in results.get('pages', {}).items()
        ])
        save_dict_to_s3({'markdown': markdown_content}, s3_markdown_path)
        
        # Load prompts
        system_prompt = load_s3_text(f's3://{bucket}/prompts/system_prompt.md')
        system_prompt_judge = load_s3_text(f's3://{bucket}/prompts/system_prompt_judge.md')
        prompt_judge = load_s3_text(f's3://{bucket}/prompts/llm_output_judge.md')
        
        scores = {}
        
        # Evaluate against each metric
        for metric in METRICS_LIST:
            prompt = load_s3_text(f's3://{bucket}/prompts/checklists/{metric}.md')
            metrics_json = json.loads(load_s3_text(f's3://{bucket}/prompts/checklists/{metric}.json'))
            
            response = invoke_bedrock(
                prompt=f"### DOCUMENT TO ASSESS {results} ###ASSESSMENT GUIDELINES {prompt} ###METRICS {metrics_json} {OUTPUT_STRUCTURE}",
                system_prompt=system_prompt,
                temperature=0.2,
                max_tokens=2000
            )
            
            scores[metric] = parse_json_string(response)
        
        # Final judge evaluation
        final_judge = invoke_bedrock(
            prompt=f"{prompt_judge} ### Assessments to judge {scores} {OUTPUT_STRUCTURE}",
            system_prompt=system_prompt_judge,
            temperature=0.2,
            max_tokens=2000
        )
        
        final_judge = parse_json_string(final_judge)
        
        final_report = {
            "scores": scores,
            "judge": final_judge
        }
        
        # Save report
        save_dict_to_s3(final_report, s3_report_path)
        
        # Update DynamoDB
        overall_rating = final_judge.get('best_output', 3)
        table.update_item(
            Key={'PK': f'PAPER#{paper_id}', 'SK': 'METADATA'},
            UpdateExpression='SET s3MarkdownUri = :md, reviewText = :review, overallRating = :rating',
            ExpressionAttributeValues={
                ':md': s3_markdown_path,
                ':review': json.dumps(final_judge),
                ':rating': overall_rating
            }
        )
        
        return {
            'statusCode': 200,
            'paperId': paper_id,
            'reportPath': s3_report_path,
            'overallRating': overall_rating
        }
    
    except Exception as e:
        print(f"Error: {str(e)}")
        return {'statusCode': 500, 'error': str(e)}
