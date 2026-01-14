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
        
        presigned_url_lambda = _lambda.Function(
            self, "PresignedUrlFunction",
            runtime=_lambda.Runtime.PYTHON_3_12,
            handler="index.handler",
            code=_lambda.Code.from_asset("lambda/upload_presigned_url"),
            environment={"BUCKET_NAME": data_bucket.bucket_name}
        )
        
        data_bucket.grant_put(presigned_url_lambda)
        
        data_bucket.enable_event_bridge_notification()
        
        trigger_bda_lambda = _lambda.Function(
            self, "TriggerBdaFunction",
            runtime=_lambda.Runtime.PYTHON_3_12,
            handler="index.handler",
            code=_lambda.Code.from_asset("lambda/trigger_bda"),
            environment={"BUCKET_NAME": data_bucket.bucket_name},
            timeout=Duration.minutes(15)
        )
        
        data_bucket.grant_read_write(trigger_bda_lambda)
        
        trigger_bda_lambda.add_to_role_policy(
            iam.PolicyStatement(
                actions=[
                    "bedrock:InvokeDataAutomationAsync",
                    "bedrock:GetDataAutomationStatus"
                ],
                resources=["*"]
            )
        )
        ## Step functions
        
        process_paper_lambda = _lambda.Function(
            self, "ProcessPaperFunction",
            runtime=_lambda.Runtime.PYTHON_3_12,
            handler="index.handler",
            code=_lambda.Code.from_asset("lambda/process_paper")
        )
        
        data_bucket.grant_read(process_paper_lambda)
        
        process_task = tasks.LambdaInvoke(
            self, "ProcessPaperTask",
            lambda_function=process_paper_lambda
        )
        
        state_machine = sfn.StateMachine(
            self, "PaperWorkflow",
            definition=process_task
        )
        
        events.Rule(
            self, "S3UploadRule",
            event_pattern=events.EventPattern(
                source=["aws.s3"],
                detail_type=["Object Created"],
                detail={
                    "bucket": {"name": [data_bucket.bucket_name]}
                }
            ),
            targets=[targets.SfnStateMachine(
                state_machine,
                input=events.RuleTargetInput.from_event_path("$.detail")
            )]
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
        papers = api.root.add_resource("papers")
        papers.add_resource("upload").add_method(
            "GET",
            apigw.LambdaIntegration(presigned_url_lambda),
            authorizer=authorizer,
            authorization_type=apigw.AuthorizationType.COGNITO
        )
