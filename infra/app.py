#!/usr/bin/env python3
import os

import aws_cdk as cdk

from stacks.cognito_stack import CognitoStack
from stacks.infra_stack import InfraStack


app = cdk.App()
cognito_stack = CognitoStack(app, "CognitoStack")
infra_stack = InfraStack(app, "InfraStack", user_pool=cognito_stack.user_pool)
app.synth()
