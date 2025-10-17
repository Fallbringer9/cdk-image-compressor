from aws_cdk import (
    Stack,
    RemovalPolicy,
    aws_s3 as s3,
    aws_logs as logs,
    Duration,
    aws_apigateway as apigw,
)
from aws_cdk.aws_lambda_python_alpha import PythonFunction
from aws_cdk import aws_lambda as _lambda
from constructs import Construct


class CdkImageCompressorStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        self.bucket = s3.Bucket(
            self, "ImageStorage",
            versioned=True,                                  # Historique d’objets (pratique / prudence)
            encryption=s3.BucketEncryption.S3_MANAGED,       # Chiffrement SSE-S3 (AES-256)
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,  # Aucune exposition publique
            enforce_ssl=True,                                # Refuse tout accès non-HTTPS
            object_ownership=s3.ObjectOwnership.BUCKET_OWNER_ENFORCED,  # ACL désactivées, ownership côté bucket
            removal_policy=RemovalPolicy.RETAIN,             # Ne pas supprimer les données par accident
            auto_delete_objects=False                        # Pas de vidage auto
        )

        image_compressor_fn = PythonFunction(
            self, "ImageCompressorFn",
            function_name="image-compressor",
            runtime=_lambda.Runtime.PYTHON_3_11,
            entry="src/compressor",
            index="handler.py",
            handler="handler",
            timeout=Duration.seconds(10),
            memory_size=512,
            environment={
                "BUCKET_NAME": self.bucket.bucket_name,
                "OUTPUT_PREFIX": "compressed/",
            },
            log_retention=logs.RetentionDays.ONE_WEEK,
        )

        # Autoriser uniquement la création d’objets dans compressed/
        self.bucket.grant_put(image_compressor_fn, "compressed/*")

        api = apigw.RestApi(
            self, "ImageCompressorApi",
            rest_api_name="image-compressor-api",
            deploy_options=apigw.StageOptions(
                stage_name="prod",
                logging_level=apigw.MethodLoggingLevel.INFO,
                metrics_enabled=True,
                data_trace_enabled=False,  # pas de logs de body
            ),
            cloud_watch_role=True,
        )
        compress_integration = apigw.LambdaIntegration(image_compressor_fn)
        api.root.add_resource("compress").add_method("POST", compress_integration)

