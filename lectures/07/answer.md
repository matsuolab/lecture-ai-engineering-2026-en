# Lecture 07 answers

## Exercise

<!-- Leave unfinished steps blank. Omit account IDs, emails, tokens, passwords and public app URLs. The STS ARN includes your email. Copy plan excerpts using the redacted command from STEP 3 item 5. -->

Filtered plan from STEP 3 item 5 (account IDs and emails redacted).

- STEP 3 final plan line: `Plan: 36 to add, 0 to change, 0 to destroy.`
- STEP 3 block from `# aws_lambda_function.chat will be created` through the closing brace

```text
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

- STEP 4 final apply line: `Apply complete! Resources: 36 added, 0 changed, 0 destroyed.`
- STEP 4 `cloudfront_distribution_id`: `E3G3VUYG6JJ95S`
- STEP 5 unauthenticated API result (first curl line): `HTTP/2 401`
- STEP 5 Lambda logs (filtered using the command in the exercise)

```text
2026-12-07T00:16:50 ... Using model: us.amazon.nova-lite-v1:0
2026-12-07T00:16:52 ... Bedrock response: {"output": {"message": {"content": [{"text": "..."}], "role": "assistant"}}, "stopReason": "end_turn", "usage": {"inputTokens": 4, "outputTokens": 43, "totalTokens": 47, "cacheReadInputTokenCount": 0, "cacheWriteInputTokenCount": 0}}
2026-12-07T00:16:52 ... REPORT RequestId: <id>  Duration: 4022.44 ms  Billed Duration: 4373 ms  Memory Size: 128 MB  Max Memory Used: 92 MB  Init Duration: 350.28 ms
```

- Observations and questions: The direct `bedrock-runtime converse` CLI call returned `ThrottlingException` (daily token limit on the personal account), but the deployed Lambda answered through the account's own Bedrock (`Using model: us.amazon.nova-lite-v1:0`), so the shared-role fallback was not needed for this request.

## Homework

<!-- Proceed in order and submit what you complete. -->

- Progress: **Basic** completed. (Implementation / Advanced 1 / Advanced 2 not attempted.)
- Work performed: Deployed the simplechat app to the assigned AWS account with Terraform (36 resources), signed in through Cognito, verified a chat answer, confirmed the API rejects unauthenticated calls (401), and read the Lambda/CloudWatch logs for the signed-in call.
- Where I used AI and what I verified myself: Used an AI assistant for guidance on the command sequence and to draft this write-up. I ran every command myself and verified the real outputs: the `401` from the unauthenticated curl, the `Using model` / `Bedrock response` / `REPORT` log lines, and the resources listed by `terraform state list`.
- Observations and questions: see the Basic results below.

### Basic results

**1. Operation (STEP 5 logs)**

| Item | Value |
|---|---|
| Time (UTC) | 2026-12-07 00:16 |
| Model | `us.amazon.nova-lite-v1:0` |
| Input tokens | 4 |
| Output tokens | 43 |
| Total tokens | 47 |
| Execution time (Duration) | 4022.44 ms |
| Billed duration | 4373 ms |
| Memory | 128 MB (max used 92 MB), Init 350.28 ms |

**2. Access (who can see the page, call the API, or sign up; what requires login)**

- **See the page:** anyone with the CloudFront URL. The static frontend (HTML/JS/CSS) is public; the S3 bucket itself is private and only served through CloudFront (Origin Access Control), with public access blocked on the bucket.
- **Call the API (`POST /chat`):** only authenticated users. API Gateway uses a Cognito authorizer, so a request without a valid Cognito JWT is rejected with **401** before the Lambda runs — confirmed by the unauthenticated curl.
- **Sign up:** nobody. Sign-up is disabled (`allow_admin_create_user_only = true`); there is no "Create Account" tab. Only emails pre-listed in `allowed_emails` exist as Cognito users.
- **Requires login:** using the chat (any call to the API). Merely loading the page does not.

**3. Architecture roles → resources (`terraform state list`)**

| Role | Service | Terraform resources |
|---|---|---|
| CDN | CloudFront | `aws_cloudfront_distribution.website`, `aws_cloudfront_origin_access_control.website` |
| Static files | S3 | `aws_s3_bucket.website`, `aws_s3_bucket_policy.website`, `aws_s3_bucket_public_access_block.website`, `aws_s3_bucket_cors_configuration.website`, `aws_s3_object.index_html`, `aws_s3_object.config_js`, `aws_s3_object.frontend["assets/..."]` |
| Sign-in | Cognito | `aws_cognito_user_pool.chatbot`, `aws_cognito_user_pool_client.chatbot`, `aws_cognito_user.allowed[0]`, `aws_api_gateway_authorizer.cognito` |
| API entry | API Gateway | `aws_api_gateway_rest_api.chatbot`, `aws_api_gateway_resource.chat`, `aws_api_gateway_method.chat_post`, `aws_api_gateway_integration.chat_post`, `aws_api_gateway_deployment.chatbot`, `aws_api_gateway_stage.prod`, CORS (`options[*]`, `gateway_response.cors[*]`), `aws_lambda_permission.api_gateway` |
| Request handling | Lambda (Python) | `aws_lambda_function.chat`, `aws_iam_role.chat_lambda`, `aws_iam_role_policy_attachment.chat_lambda_basic` |
| Answers | Bedrock (Nova Lite) | `aws_iam_role_policy.chat_lambda_bedrock` (`bedrock:InvokeModel`, `bedrock:InvokeModelWithResponseStream`, `sts:AssumeRole` for the shared role) + `MODEL_ID` env var on the Lambda |
| Logs | CloudWatch Logs | `aws_cloudwatch_log_group.chat_lambda` |

**4. Estimated monthly inference cost**

Assumed usage: 100 users × 10 questions × 20 days = **20,000 calls/month**.
Model: `us.amazon.nova-lite-v1:0`. Bedrock on-demand rates (us-east-1): input **$0.06 / 1M tokens**, output **$0.24 / 1M tokens**.

Using the tokens observed in the log (4 input / 43 output per call):

- Input: 20,000 × 4 = 80,000 tokens = 0.08M × $0.06 = **$0.0048**
- Output: 20,000 × 43 = 860,000 tokens = 0.86M × $0.24 = **$0.2064**
- **Bedrock inference ≈ $0.21 / month**

The observed call was a trivial "hello". With ongoing conversation, the history is re-sent as input each turn, so a realistic prompt is larger. Example at 500 input / 300 output tokens per call:

- Input: 20,000 × 500 = 10M × $0.06 = $0.60
- Output: 20,000 × 300 = 6M × $0.24 = $1.44
- **Bedrock inference ≈ $2.04 / month**

Other services (approximate, before free-tier discounts):

- **Lambda:** 20,000 invocations × ~4.4 s at 128 MB ≈ ~$0.18 (largely covered by the free tier).
- **API Gateway (REST):** 20,000 requests × $3.50/1M ≈ $0.07.
- **CloudFront + S3 + CloudWatch Logs:** a few cents for this traffic; mostly within the free tier.

**Total ≈ $0.30–$2.50 / month** depending on prompt size, before free-tier discounts (free-tier eligibility checked separately).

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

- Cleanup status: **done** (2026-12-07). All AWS resources destroyed and the Terraform state bucket deleted.
- Final `terraform destroy` line: `Destroy complete! Resources: 36 destroyed.`
- Final state bucket deletion line (redact the account ID): state bucket `simplechat-tfstate-<ACCOUNT_ID>-us-east-1` deleted (no managed resources in state).
