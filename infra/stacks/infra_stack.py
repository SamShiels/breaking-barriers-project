from aws_cdk import (
    Stack,
    RemovalPolicy,
    CfnOutput,
    aws_s3 as s3,
    aws_lambda as _lambda,
    aws_iam as iam,
    aws_apigateway as apigw,
    aws_stepfunctions as sfn,
    aws_stepfunctions_tasks as tasks,
    aws_events as events,
    aws_events_targets as targets,
    aws_cloudfront as cloudfront,
    aws_cloudfront_origins as origins,
    aws_dynamodb as dynamodb,
    aws_s3_notifications as s3n,
    Duration
)
from constructs import Construct

class InfraStack(Stack):

    def __init__(self, scope: Construct, construct_id: str, user_pool, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        ## Frontend

        # Website hosting bucket
        website_bucket = s3.Bucket(
            self, "WebsiteBucket",
            removal_policy=RemovalPolicy.DESTROY,
            auto_delete_objects=True,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL
        )
        
        # CloudFront distribution
        distribution = cloudfront.Distribution(
            self, "WebsiteDistribution",
            default_behavior=cloudfront.BehaviorOptions(
                origin=origins.S3Origin(website_bucket),
                viewer_protocol_policy=cloudfront.ViewerProtocolPolicy.REDIRECT_TO_HTTPS
            ),
            default_root_object="index.html",
            error_responses=[
                cloudfront.ErrorResponse(
                    http_status=404,
                    response_page_path="/index.html",
                    response_http_status=200
                )
            ]
        )
        
        CfnOutput(self, "WebsiteBucketName", value=website_bucket.bucket_name)
        CfnOutput(self, "DistributionDomainName", value=distribution.distribution_domain_name)
        CfnOutput(self, "DistributionUrl", value=f"https://{distribution.distribution_domain_name}")

        ## DynamoDB

        # Paper Review Table Schema
        # -------------------------
        # Key Attributes:
        #   - PK (String): "PAPER#<paperId>"
        #   - SK (String): "METADATA"
        #   - GSI1PK (String): "RATING"
        #   - GSI1SK (String): "<overallRating>#<uploadedAt>"
        #
        # Non-Key Attributes:
        #   - paperId (String): Unique paper identifier
        #   - name (String): Paper title
        #   - authors (List<String>): List of author names
        #   - s3Uri (String): S3 location of PDF file
        #   - s3MarkdownUri (String): S3 location of markdown version
        #   - uploadedAt (String): ISO8601 timestamp
        #   - s3ReportReviewUri (String): S3 location of review report
        #   - overallRating (Number): Overall rating 1-5
        #   - published (Boolean): Publication status
        #
        # Example:
        # {
        #   "PK": "PAPER#abc123",
        #   "SK": "METADATA",
        #   "paperId": "abc123",
        #   "name": "Effects of Treatment X on Dementia",
        #   "authors": ["Smith J", "Doe A"],
        #   "s3Uri": "s3://bucket/papers/abc123.pdf",
        #   "s3MarkdownUri": "s3://bucket/papers/abc123.md",
        #   "uploadedAt": "2024-01-15T10:30:00Z",
        #   "s3ReportReviewUri": "s3://bucket/reports/abc123-review.pdf",
        #   "overallRating": 4,
        #   "published": true,
        #   "GSI1PK": "RATING",
        #   "GSI1SK": "4#2024-01-15T10:30:00Z"
        # }

        paper_table = dynamodb.Table(
            self, "PaperReviewTable",
            partition_key=dynamodb.Attribute(name="PK", type=dynamodb.AttributeType.STRING),
            sort_key=dynamodb.Attribute(name="SK", type=dynamodb.AttributeType.STRING),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            removal_policy=RemovalPolicy.DESTROY
        )
        
        paper_table.add_global_secondary_index(
            index_name="GSI1",
            partition_key=dynamodb.Attribute(name="GSI1PK", type=dynamodb.AttributeType.STRING),
            sort_key=dynamodb.Attribute(name="GSI1SK", type=dynamodb.AttributeType.STRING)
        )
        
        CfnOutput(self, "PaperTableName", value=paper_table.table_name)

        ## Data

        data_bucket = s3.Bucket(
            self, "UploadBucket",
            versioned=True,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            removal_policy=RemovalPolicy.DESTROY,
            auto_delete_objects=True,
            cors=[
                s3.CorsRule(
                    allowed_methods=[s3.HttpMethods.GET, s3.HttpMethods.PUT, s3.HttpMethods.POST],
                    allowed_origins=["*"],
                    allowed_headers=["*"]
                )
            ]
        )
        
        upload_paper_lambda = _lambda.Function(
            self, "PresignedUrlFunction",
            runtime=_lambda.Runtime.PYTHON_3_12,
            handler="index.handler",
            code=_lambda.Code.from_asset("lambda/upload_paper"),
            environment={
                "BUCKET_NAME": data_bucket.bucket_name,
                "TABLE_NAME": paper_table.table_name
            }
        )
        
        data_bucket.grant_put(upload_paper_lambda)
        paper_table.grant_write_data(upload_paper_lambda)
        
        ## Bedrock Analysis Lambda
        
        bedrock_lambda = _lambda.Function(
            self, "BedrockAnalysisFunction",
            runtime=_lambda.Runtime.PYTHON_3_12,
            handler="index.handler",
            code=_lambda.Code.from_asset("lambda/bedrock_analysis"),
            environment={
                "BUCKET_NAME": data_bucket.bucket_name,
                "TABLE_NAME": paper_table.table_name,
                "KNOWLEDGE_BASE_ID": "78RDS8NXP4"
            },
            timeout=Duration.minutes(15),
            memory_size=1024
        )
        
        data_bucket.grant_read_write(bedrock_lambda)
        paper_table.grant_read_write_data(bedrock_lambda)
        
        bedrock_lambda.add_to_role_policy(
            iam.PolicyStatement(
                actions=[
                    "bedrock:InvokeModel",
                    "bedrock:InvokeDataAutomationAsync",
                    "bedrock:GetDataAutomationStatus",
                    "bedrock:Retrieve",
                    "bedrock:RetrieveAndGenerate",
                    "bedrock:GetInferenceProfile"
                ],
                resources=["*"]
            )
        )
        
        # S3 trigger for Bedrock Lambda
        data_bucket.add_event_notification(
            s3.EventType.OBJECT_CREATED,
            s3n.LambdaDestination(bedrock_lambda),
            s3.NotificationKeyFilter(prefix="papers/", suffix="/paper.pdf")
        )
        
        ## Cognito Authorizer
        authorizer = apigw.CognitoUserPoolsAuthorizer(
            self, "ApiAuthorizer",
            cognito_user_pools=[user_pool]
        )

        ## API Gateway
        
        api = apigw.RestApi(
            self, "PapersApi",
            default_cors_preflight_options=apigw.CorsOptions(
                allow_origins=apigw.Cors.ALL_ORIGINS,
                allow_methods=apigw.Cors.ALL_METHODS,
                allow_headers=["*"]
            )
        )
        list_papers_lambda = _lambda.Function(
            self, "ListPapersFunction",
            runtime=_lambda.Runtime.PYTHON_3_12,
            handler="index.handler",
            code=_lambda.Code.from_asset("lambda/list_papers"),
            environment={"TABLE_NAME": paper_table.table_name}
        )
        
        paper_table.grant_read_data(list_papers_lambda)
        
        get_paper_lambda = _lambda.Function(
            self, "GetPaperFunction",
            runtime=_lambda.Runtime.PYTHON_3_12,
            handler="index.handler",
            code=_lambda.Code.from_asset("lambda/get_paper"),
            environment={"TABLE_NAME": paper_table.table_name}
        )
        
        paper_table.grant_read_data(get_paper_lambda)
        
        download_paper_lambda = _lambda.Function(
            self, "DownloadPaperFunction",
            runtime=_lambda.Runtime.PYTHON_3_12,
            handler="index.handler",
            code=_lambda.Code.from_asset("lambda/download_paper"),
            environment={
                "TABLE_NAME": paper_table.table_name,
                "BUCKET_NAME": data_bucket.bucket_name
            }
        )
        
        paper_table.grant_read_data(download_paper_lambda)
        data_bucket.grant_read(download_paper_lambda)
        
        update_paper_lambda = _lambda.Function(
            self, "UpdatePaperFunction",
            runtime=_lambda.Runtime.PYTHON_3_12,
            handler="index.handler",
            code=_lambda.Code.from_asset("lambda/update_paper"),
            environment={"TABLE_NAME": paper_table.table_name}
        )
        
        paper_table.grant_read_write_data(update_paper_lambda)
        
        query_rag_lambda = _lambda.Function(
            self, "QueryRagFunction",
            runtime=_lambda.Runtime.PYTHON_3_12,
            handler="index.handler",
            code=_lambda.Code.from_asset("lambda/query_rag"),
            environment={"KNOWLEDGE_BASE_ID": "78RDS8NXP4"},
            timeout=Duration.minutes(2),
            memory_size=512
        )
        
        query_rag_lambda.add_to_role_policy(
            iam.PolicyStatement(
                actions=[
                    "bedrock:RetrieveAndGenerate",
                    "bedrock:Retrieve",
                    "bedrock:GetInferenceProfile"
                ],
                resources=["*"]
            )
        )
        
        papers = api.root.add_resource("papers")
        papers.add_method(
            "POST",
            apigw.LambdaIntegration(upload_paper_lambda),
            authorizer=authorizer,
            authorization_type=apigw.AuthorizationType.COGNITO
        )
        papers.add_method(
            "GET",
            apigw.LambdaIntegration(list_papers_lambda),
            authorizer=authorizer,
            authorization_type=apigw.AuthorizationType.COGNITO
        )
        
        paper_by_id = papers.add_resource("{paperId}")
        paper_by_id.add_method(
            "GET",
            apigw.LambdaIntegration(get_paper_lambda),
            authorizer=authorizer,
            authorization_type=apigw.AuthorizationType.COGNITO
        )
                
        paper_by_id.add_method(
            "PUT",
            apigw.LambdaIntegration(update_paper_lambda),
            authorizer=authorizer,
            authorization_type=apigw.AuthorizationType.COGNITO
        )
        
        paper_by_id.add_resource("download").add_method(
            "GET",
            apigw.LambdaIntegration(download_paper_lambda),
            authorizer=authorizer,
            authorization_type=apigw.AuthorizationType.COGNITO
        )
        
        query = api.root.add_resource("query")
        query.add_method(
            "POST",
            apigw.LambdaIntegration(query_rag_lambda),
            authorizer=authorizer,
            authorization_type=apigw.AuthorizationType.COGNITO
        )
