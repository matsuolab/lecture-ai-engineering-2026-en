# simplechat — Bedrock chat app (Lecture 07)

The app uses Bedrock for replies and Amazon Cognito for sign-in. Terraform defines the AWS resources. See the [exercise and homework](../lectures/07/problem.md).

## Architecture

![Architecture diagram](architecture.png)

CloudFront serves `index.html`, JS and `config.js` stored in S3. Cognito accounts are created from `allowed_emails` and receive temporary passwords. The frontend sends the token to `POST /chat` in API Gateway. API Gateway validates it and calls Python Lambda, which calls Bedrock and writes logs to CloudWatch. Terraform creates the frontend config with API and Cognito identifiers.

## Files

```text
simplechat/
├── architecture.png
├── frontend/
├── lambda/
│   └── index.py
├── scripts/
│   ├── setup-state-bucket.sh
│   └── delete-state-bucket.sh
└── terraform/
    ├── versions.tf
    ├── providers.tf
    ├── variables.tf
    ├── terraform.tfvars.example
    ├── backend.hcl.example
    ├── cognito.tf
    ├── frontend_hosting.tf
    ├── frontend_upload.tf
    ├── lambda.tf
    ├── api_gateway.tf
    ├── outputs.tf
    ├── templates/config.js.tftpl
    └── .terraform.lock.hcl
```

## Settings in terraform.tfvars

- `aws_region` defaults to `us-east-1`. Set your own `allowed_account_ids` to prevent deployment to another account.
- `allowed_emails` is required. Use real assigned addresses for this app. The example domain is rejected. Sign-up is disabled.
- `project_name` defaults to `simplechat`. Change it for another deployment in the same account.
- `model_id` defaults to `us.amazon.nova-lite-v1:0`. `shared_bedrock_role_arn` is the [temporary fallback](../lectures/07/problem.md#shared-bedrock).
- `lambda_timeout_seconds` defaults to 30 and `log_retention_days` to seven.

## Commands

Run from the repository root after AWS sign-in. Edit `terraform.tfvars` after copying it. Review the plan before applying or removing your resources. Use the full procedure in the exercise.

```bash
aws sts get-caller-identity

./simplechat/scripts/setup-state-bucket.sh

(cd simplechat/frontend && npm ci && npm run build)

cd simplechat/terraform
cp terraform.tfvars.example terraform.tfvars
terraform init -backend-config=backend.hcl
terraform fmt -check
terraform validate
terraform plan -out=day7.tfplan
terraform apply day7.tfplan
terraform output

```

After deleting the app resources, delete the state bucket. Stopping Codespaces alone does not stop AWS charges.

```bash
terraform plan -destroy
terraform destroy
cd ../..
./simplechat/scripts/delete-state-bucket.sh
```

## State

The versioned, encrypted S3 bucket uses `simplechat/terraform.tfstate`, blocks public access and requires HTTPS. The state survives Codespace deletion. Keep state and plans out of Git. They contain resource IDs and settings in plaintext. Avoid manual state edits or deletion. The S3 `terraform.tfstate.tflock` blocks concurrent changes. For a private bucket the script also denies requests over plain HTTP.

## Troubleshooting

Compare the URL with `terraform output cloudfront_url`. For 401/403 check the Cognito token and sign-in. For 400 read `error` and verify the request. Messages have a 4000-character limit. For 500 inspect Lambda's `Error:` lines for permissions, model ID or request format. For timeouts check Lambda's timeout and the upstream response time.

### Lambda logs

```bash
cd simplechat/terraform
aws logs tail "/aws/lambda/$(terraform output -raw chat_lambda_function_name)" --since 10m
aws logs tail "/aws/lambda/$(terraform output -raw chat_lambda_function_name)" --follow
```

### API Gateway console test

In your own account open **API Gateway → API → simplechat-api → /chat → POST → Test**. This console feature allows testing independently of browser sign-in. Enter the header and body:

```text
Content-Type: application/json
```

```json
{
  "message": "Tell me about AI and Machine learning",
  "conversationHistory": []
}
```

### Lambda test

Use the console's Test tab on `simplechat-chat` with this event:

```json
{
  "body": "{\"message\":\"Tell me the story of Momotaro in three lines.\",\"conversationHistory\":[]}",
  "resource": "/chat",
  "path": "/chat",
  "httpMethod": "POST",
  "headers": {
    "Content-Type": "application/json"
  }
}
```

Alternatively run from `simplechat/terraform`:

```bash
aws lambda invoke \
  --function-name "$(terraform output -raw chat_lambda_function_name)" \
  --cli-binary-format raw-in-base64-out \
  --payload '{"body":"{\"message\":\"Tell me the story of Momotaro in three lines.\",\"conversationHistory\":[]}"}' \
  response.json && cat response.json
```

### Sign-in errors

Compare the user's email with `allowed_emails`. If you need to resend an expired or lost invitation for a configured user, use:

```bash
aws cognito-idp admin-create-user --user-pool-id "$(terraform output -raw user_pool_id)" \
  --username "YOUR_EMAIL" --message-action RESEND
```

### State lock

Wait for the active Terraform command. If it was interrupted and you confirmed nothing is running, inspect the reported lock ID and release that lock only:

```bash
terraform force-unlock "LOCK_ID"
```
