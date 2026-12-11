
# Lecture 07 answers

## Exercise

- STEP 3 final plan line: Not performed.
- STEP 3 Lambda plan block: Not available.
- STEP 4 final apply line: Not performed.
- STEP 4 CloudFront distribution ID: Not available.
- STEP 5 unauthenticated API result: Not tested.
- STEP 5 Lambda logs: Not available.

- Observations and questions

AWS deployment and live application testing were not performed because I maintained a zero-AWS-spend constraint. No deployment evidence or live inference logs are available.

## Homework

- Progress: Basic - partially completed.

- Work performed

1. Checked the repository and `lec07` branch.
2. Checked the local Node.js and npm environment.
3. Installed frontend dependencies using `npm.cmd ci`.
4. Successfully completed the frontend production build using `npm.cmd run build`.
5. Reviewed Terraform configurations for S3, CloudFront, Cognito, API Gateway, Lambda, IAM, CloudWatch, variables and outputs.
6. Reviewed Lambda request validation, conversation history, Bedrock invocation and response parsing.
7. Verified the Bedrock invocation permissions and Lambda logging permissions in the Terraform source.

- Basic results (operation, access, architecture and monthly estimate)

**Operation**

The application was not deployed. No AWS resources were provisioned as part of this workflow. The frontend production build completed successfully locally.

**Access**

According to the Terraform configuration:
- CloudFront is intended to distribute the frontend.
- S3 stores the static frontend files.
- Cognito manages user authentication.
- API Gateway protects the chat POST endpoint using a Cognito authorizer.
- A valid authorization token is required for the protected chat endpoint.
- User creation is administratively controlled.

These access controls were reviewed in source code, not tested against a live deployment.

**Architecture**

1. CloudFront - frontend distribution.
2. Amazon S3 â€” static frontend hosting.
3. Amazon Cognito â€” user authentication.
4. Amazon API Gateway â€” chat API and authorization.
5. AWS Lambda â€” request processing and model invocation.
6. Amazon Bedrock â€” configured Nova Lite model.
7. Amazon CloudWatch â€” Lambda execution logs.
8. S3 â€” Terraform state storage when configured.

**Monthly inference cost estimate**

Assumptions:
- 100 users.
- 10 questions per user per day.
- 20 working days per month.
- 20,000 requests per month.
- 1,000 input tokens and 300 output tokens per request.

Using illustrative Nova Lite rates of $0.06 per million input tokens and $0.24 per million output tokens:

Input tokens = 20,000 x 1,000 = 20 million.

Output tokens = 20,000 x 300 = 6 million.

Input cost = 20 Ã— $0.06 = $1.20.

Output cost = 6 Ã— $0.24 = $1.44.

Estimated monthly inference cost = **$2.64**.

This is a theoretical inference-only estimate, not actual usage or a bill. Infrastructure costs are excluded. Actual input usage may increase because conversation history is included in subsequent requests.

- Where you used AI and what you verified yourself

AI assistance was used to understand the assignment, review the Terraform architecture, interpret the Lambda implementation and organize the cost calculation.

I independently checked the repository branch, local environment, frontend dependency installation, successful production build, Terraform configuration, IAM permissions and Lambda response parsing.

No claim of successful AWS deployment or live API testing is made.

- Observations and questions

The local frontend build succeeded. The application architecture and authentication flow were reviewed. Deployment, live sign-in, API testing, Bedrock inference and CloudWatch log verification remain incomplete.

### Implementation

Not attempted.

### Advanced 1

Not attempted.

### Advanced 2

Not attempted.

## Cleanup

- Cleanup status: Not applicable for this workflow. No AWS application resources or Terraform state bucket were provisioned as part of this workflow.
- Final `terraform destroy` line: Not applicable â€” no deployment was performed.
- Final state bucket deletion line: Not applicable â€” no state bucket was created as part of this workflow.
