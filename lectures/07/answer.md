# Lecture 07 answers

## Exercise

<!-- Leave unfinished steps blank. Omit account IDs, emails, tokens, passwords and public app URLs. The STS ARN includes your email. Copy plan excerpts using the redacted command from STEP 3 item 5. -->

Paste the filtered plan from STEP 3 item 5.

- STEP 3 final plan line: Plan: 36 to add, 0 to change, 0 to destroy.

- STEP 3 block from `# aws_lambda_function.chat will be created` through the closing brace

```
# aws_lambda_function.chat will be created
  + resource "aws_lambda_function" "chat" {
      + architectures                  = (known after apply)
      + arn                            = (known after apply)
      + code_sha256                    = (known after apply)
      + filename                       = "./.build/chat_lambda.zip"
      + function_name                  = "simplechat-chat"
      + handler                        = "index.lambda_handler"
      + id                             = (known after apply)
      + invoke_arn                     = (known after apply)
      + last_modified                  = (known after apply)
      + memory_size                    = 128
      + package_type                   = "Zip"
      + publish                        = false
      + qualified_arn                  = (known after apply)
      + qualified_invoke_arn           = (known after apply)
      + region                         = "us-east-1"
      + reserved_concurrent_executions = -1
      + response_streaming_invoke_arn  = (known after apply)
      + role                           = (known after apply)
      + runtime                        = "python3.14"
      + signing_job_arn                = (known after apply)
      + signing_profile_version_arn    = (known after apply)
      + skip_destroy                   = false
      + source_code_hash               = "97za2F2JQ5p2DkQFhVZZKgsRebHPG5rElraaqnXIPoM="
      + source_code_size               = (known after apply)
      + tags_all                       = {
          + "Environment" = "Dev"
          + "ManagedBy"   = "Terraform"
          + "Project"     = "simplechat"
        }
      + timeout                        = 30
      + version                        = (known after apply)

      + environment {
          + variables = {
              + "MODEL_ID"                = "us.amazon.nova-lite-v1:0"
              + "SHARED_BEDROCK_ROLE_ARN" = "arn:aws:iam::<ACCOUNT_ID>:role/simplechat-shared-bedrock"
            }
        }

      + ephemeral_storage (known after apply)

      + logging_config (known after apply)

      + tracing_config (known after apply)
    }

```

- STEP 4 final apply line: Apply complete! Resources: 36 added, 0 changed, 0 destroyed.

- STEP 4 `cloudfront_distribution_id`: E3I7ASXEO780QC
- STEP 5 unauthenticated API result (first curl line): HTTP/2 401
- STEP 5 Lambda logs (filtered using the command in the exercise)

```
2026-12-02T03:18:17.592000+00:00 2026/12/02/[$LATEST]38a2036b75114d1bb605431b02865fc1 Using model: us.amazon.nova-lite-v1:0
2026-12-02T03:18:21.716000+00:00 2026/12/02/[$LATEST]38a2036b75114d1bb605431b02865fc1 Bedrock response: {"output": {"message": {"content": [{"text": "I am an AI system built by a team of inventors at Amazon. I'm here to assist you with any questions or tasks you have. If you need help with something specific, feel free to let me know!"}], "role": "assistant"}}, "stopReason": "end_turn", "usage": {"inputTokens": 63, "outputTokens": 45, "totalTokens": 108, "cacheReadInputTokenCount": 0, "cacheWriteInputTokenCount": 0}}
2026-12-02T03:18:21.732000+00:00 2026/12/02/[$LATEST]38a2036b75114d1bb605431b02865fc1 REPORT RequestId: d0fa1141-1284-43de-b46e-40bde2b284ed Duration: 6164.77 ms    Billed Duration: 6522 ms        Memory Size: 128 MB     Max Memory Used: 92 MB  Init Duration: 356.80 ms

```

- Observations and questions:
I have build and deploy the frontend and supporting infrastructure to AWS, not developing the UI from scratch. It uses several AWS services: S3 and CloudFront for hosting, Cognito for authentication, API Gateway for API access, Lambda for backend processing, and Amazon Bedrock (Nova Lite) for generating responses. I initially confused AWS CLI authentication in Codespaces with Cognito authentication for accessing the chatbot. They serve different purposes. 

How do the frontend, API Gateway, Lambda, and Bedrock communicate with each other during a chat request?



## Homework

<!-- Proceed in order and submit what you complete. -->

- Progress (Basic)
- Work performed: I ran terraform state list to identify the AWS resources and services used in my chatbot deployment. I also used aws logs tail to inspect Lambda execution logs, including the model ID, input/output tokens, and execution duration from an example chat. Based on this information, I estimated the monthly AWS costs using assumed usage of 10 users and 6,000 requests per month. I also checked the official AWS website for each service's pricing and calculated the estimated costs based on these assumptions.

- Basic results (operation, access, architecture and monthly estimate):

| Metric | Recorded Value |
|---|---|
| Model | `us.amazon.nova-lite-v1:0` |
| Input tokens | 237 |
| Output tokens | 108 |
| Total tokens | 345 |
| Lambda execution duration | 4,808.42 ms (~4.81 seconds) |
| Billed duration | 5,134 ms |
| Memory allocated | 128 MB |
| Maximum memory used | 92 MB |
| Lambda initialization duration | 324.74 ms |

### Access Control

- **View the webpage:** Anyone with the CloudFront URL can open the chatbot webpage. However, signing in is required to use the chatbot. Only users whose email addresses are registered in the Terraform configuration (`allowed_emails`) and provisioned in Amazon Cognito can log in and access the chatbot.
- **Call the API:** Anyone can technically send a request to your API endpoint. However, only users with valid Amazon Cognito authentication can successfully call the chat API. This is set in the Terraform configuration.
- **Sign up / log in:** Users need an account in the Cognito User Pool to log in. Terraform provisions an allowed user through `aws_cognito_user.allowed[0]`.

### Architecture Role Mapping

| Architecture role | AWS resource in Terraform state | Purpose |
|---|---|---|
| Serve the UI | `aws_cloudfront_distribution.website` | Delivers the chatbot webpage. |
| Store UI files | `aws_s3_bucket.website` | Stores frontend files (HTML, JS, CSS). |
| Authenticate users | `aws_cognito_user_pool.chatbot` | Manages user authentication. |
| Verify API token | `aws_api_gateway_authorizer.cognito` | Verifies Cognito tokens. |
| API entry point | `aws_api_gateway_rest_api.chatbot` | Receives chatbot API requests. |
| App processing | `aws_lambda_function.chat` | Processes chat requests. |
| Generate answer | `us.amazon.nova-lite-v1:0` (Bedrock model ID) | Generates AI responses. |
| Store logs | `aws_cloudwatch_log_group.chat_lambda` | Stores Lambda execution logs. |

### Supporting Resources

| Resource | Purpose |
|---|---|
| `aws_cognito_user.allowed[0]` | Creates an authorized chatbot user. |
| `aws_cognito_user_pool_client.chatbot` | Connects the frontend to Cognito. |
| `aws_api_gateway_integration.chat_post` | Connects API Gateway to Lambda. |
| `aws_iam_role.chat_lambda` | Gives Lambda an execution role. |
| `aws_s3_object.index_html` and `aws_s3_object.frontend[...]` | Upload frontend files to S3. |
| `aws_cloudfront_origin_access_control.website` | Allows CloudFront to securely access S3. |

### Assumptions

Assuming 10 users, each asking 30 questions per weekday over 20 working days, resulting in **6,000 chatbot requests per month**. The deployment region is `us-east-1`.

The estimation uses the observed CloudWatch logs: 237 input tokens, 108 output tokens, 128 MB Lambda memory allocation, and 5.134 seconds average billed duration per request. Frontend storage is assumed to be 2 MB, with each user visiting once per weekday and downloading approximately 4 frontend files per visit.

### 1. Generate AI Responses — Amazon Bedrock

**Terraform reference:** Model ID `us.amazon.nova-lite-v1:0` (from `terraform output model_id`;).Using Amazon Bedrock Standard on-demand rates of $0.06 per million input tokens and $0.24 per million output tokens:

Input: (6,000 × 237 / 1,000,000) × $0.06 = $0.08532. Output: (6,000 × 108 / 1,000,000) × $0.24 = $0.15552.
**Estimated Bedrock cost: $0.24084/month.**

### 2. API Entry Point — Amazon API Gateway

**Terraform reference:** `aws_api_gateway_rest_api.chatbot`, `aws_api_gateway_stage.prod`, `aws_api_gateway_integration.chat_post`.

The application uses REST API. At $3.50 per million requests: (6,000 / 1,000,000) × $3.50 = **$0.021/month**.

### 3. Backend Processing — AWS Lambda

**Terraform reference:** `aws_lambda_function.chat`, `aws_iam_role.chat_lambda`, `aws_lambda_permission.api_gateway`.

Using the observed 128 MB memory allocation (0.125 GB), 5.134-second billed duration, and AWS x86 rates of $0.0000166667 per GB-second and $0.20 per million requests:

Request cost: (6,000 / 1,000,000) × $0.20 = $0.0012. Compute cost: 6,000 × 0.125 × 5.134 × $0.0000166667 = $0.06418. **Estimated Lambda cost: $0.06538/month.**

### 4. Deliver Frontend — Amazon CloudFront

**Terraform reference:** `aws_cloudfront_distribution.website`, `aws_cloudfront_origin_access_control.website`.

CloudFront delivers the chatbot webpage. Assuming four frontend file requests per visit, monthly usage is 800 HTTP/HTTPS requests and approximately 400 MB of data transfer. This is below the stated monthly allowances of 10 million requests and 1 TB data transfer.

**Estimated CloudFront cost: $0/month**, assuming the applicable free allowance is available.

### 5. Store Frontend Files — Amazon S3

**Terraform reference:** `aws_s3_bucket.website`, `aws_s3_object.index_html`, `aws_s3_object.config_js`, `aws_s3_object.frontend[...]`.

S3 stores the chatbot's HTML, JavaScript, CSS and configuration files. Using S3 Standard rates of $0.023 per GB-month for storage and $0.0004 per 1,000 GET requests:

Storage: 0.002 GB × $0.023 = $0.000046.
GET requests: (800 / 1,000) × $0.0004 = $0.00032.
Data transfer from S3 to CloudFront: $0. **Estimated S3 cost: $0.000366/month.**

### 6. User Authentication — Amazon Cognito

**Terraform reference:** `aws_cognito_user_pool.chatbot`, `aws_cognito_user_pool_client.chatbot`, `aws_cognito_user.allowed[0]`.

Cognito manages chatbot user authentication. Assuming 10 unique monthly active users (MAUs) and a Lite or Essentials pricing tier, usage is below the 10,000-MAU monthly free allowance. **Estimated Cognito cost: $0/month**

### 7. Logging and Monitoring — Amazon CloudWatch

**Terraform reference:** `aws_cloudwatch_log_group.chat_lambda`.

Assuming 2 KB of logs per invocation:
6,000 × 2 KB = approximately 12 MB of logs per month. This is below the applicable 5 GB monthly free allowance. **Estimated CloudWatch cost: $0/month**, assuming the free allowance is available.

### 8. Estimated Monthly Cost Summary

| AWS Service | Estimated Monthly Cost |
|---|---:|
| Amazon Bedrock | $0.24084 |
| API Gateway | $0.02100 |
| AWS Lambda | $0.06538 |
| CloudFront | $0 |
| Amazon S3 | $0.000366 |
| Amazon Cognito | $0 |
| Amazon CloudWatch | $0 |
| **Total** | **$0.327586** |

**Estimated total: approximately $0.33/month.**

This estimate is before free-tier discounts and credits, except where applicable free allowances are explicitly assumed. Verified prices through AWS website directly.

- Where you used AI and what you verified yourself: I used AI to help explain AWS services, understand pricing calculations, and refine my wording and README structure. However, I performed all commands, AWS checks, calculations, and README writing manually. I independently verified each service's pricing through the official AWS website and checked the Terraform state and CloudWatch logs to ensure everything matched my actual deployment.

- Observations and questions: I think AWS is quite convenient, especially for smaller applications, but we still need to be careful with the pricing since each service has its own costs. Deployment is also more complex than I initially thought. It's not just about hosting a website, but also involves different services, configurations, security, and cost management. Moving from a local environment to a publicly accessible application makes me realize that there are many more things to consider. It was interesting to understand what happens behind the scenes and how all these services work together. 

I'm still a bit confused about the many AWS services available and when to use each one. How do we decide which services are the most suitable for an application while balancing simplicity, security, scalability, and cost?

### Implementation

- Change and reason
- Plan differences (final line and changed resources)
- Before/after results for the same question
- Rollback procedure and result

### Advanced 1

- Provider and model
- API details (authentication and request/response format)
- How the API key was provided (omit the key)
- Observed failure and evidence for its cause and fix
- Results (for example Lambda logs)
- Restoration before Advanced 2 (final plan line and `Using model:`)

### Advanced 2

<!-- Redact IDs and emails. Use the redacted STEP 3 command for plan excerpts. -->

- 2-1 criteria set before Green
- 2-1 Green change
- 2-1 final plan lines for alias, canary, switch and rollback
- 2-1 canary counts by version and observed differences
- 2-1 switch or rollback decision and reason
- 2-1 rollback time
- 2-1 drift after changing the alias outside Terraform and how you reconciled it
- 2-2 AI used and prompt
- 2-2 deployment report and decision
- 2-2 canary report and decision
- 2-2 switch report and decision
- 2-2 AI mistakes or rule violations and differences from 2-1

## Cleanup

<!-- Complete and push when done with AWS. If continuing beyond the deadline, record the planned cleanup date and update this section afterward. -->

- Cleanup status (done / scheduled, with date)
- Final `terraform destroy` line
- Final state bucket deletion line (redact the account ID)
