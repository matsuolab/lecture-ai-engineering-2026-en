# Lecture 07 exercises and homework — Deploy a chat app to AWS

## Goals

Deploy an Amazon Bedrock chat app to your assigned AWS account with Terraform. Read the plan to verify the target, resources, and permissions before applying it. Test sign-in, answers, and logs at the public URL, estimate monthly costs, then make one change, redeploy, and clean up.

Work in GitHub Codespaces on your fork. Sign in to the account issued by the course with `aws sso login`. The exercise uses Bedrock. Advanced 1 can reuse your Lecture 01 Gemini API key.

## The app

[Simplechat](../../simplechat/) requires users to sign in. [Architecture diagram](../../simplechat/architecture.png)

| Role | Service | Definition |
|---|---|---|
| CDN | CloudFront | `simplechat/terraform/frontend_hosting.tf` |
| Static files | S3 | `frontend_hosting.tf`, `frontend_upload.tf` |
| Sign-in | Cognito | `cognito.tf` |
| API entry | API Gateway | `api_gateway.tf` |
| Request handling | Lambda (Python) | `lambda.tf`, `simplechat/lambda/index.py` |
| Answers | Bedrock (Amazon Nova Lite) | `lambda.tf` sets model and permissions |
| Logs | CloudWatch Logs | `lambda.tf` |

A separate S3 bucket stores Terraform state, which maps the configuration to the deployed resources.

## Files to use

During the exercise you edit `simplechat/terraform/terraform.tfvars`, copied from [terraform.tfvars.example](../../simplechat/terraform/terraform.tfvars.example). In STEP 3 enter your own account ID and email. Consult the [Terraform definitions](../../simplechat/terraform/) and [Lambda handler](../../simplechat/lambda/index.py). In STEP 2 run the [state bucket setup script](../../simplechat/scripts/setup-state-bucket.sh) and build the [React frontend](../../simplechat/frontend/) with Vite. Use the [deletion script](../../simplechat/scripts/delete-state-bucket.sh) at cleanup. The [app README](../../simplechat/README.md) covers architecture, commands, and troubleshooting.

## Cost and cleanup

AWS charges can continue while resources exist, including after you stop or delete Codespaces. Submit the exercise and homework before [cleanup](#cleanup) once you are done with AWS. To continue beyond the deadline, record your planned cleanup time in `answer.md` and update it after cleanup. Charges continue in the meantime. S3 state lets you [resume in a new Codespace](#new-codespace).

## Exercise (30 minutes)

Preparation through STEP 6 takes about 26 minutes. You can prepare before class.

### Preparation — Create the lec07 branch and update Codespaces (about 5 minutes)

1. On your GitHub fork choose **Sync fork → Update branch** if available.
2. Run in the Codespaces terminal:

```bash
git switch main
git pull --no-rebase
git switch -c lec07
```

3. In the top search box run **Codespaces: Rebuild Container** and select **Rebuild**. Allow a few minutes. Your files are retained.
4. Reconnect and verify the branch and tool versions:

```bash
git branch --show-current
terraform version
aws --version
node --version
```

Use `git switch lec07` if the branch already exists or if you are still on `main`. Rebuild or create a fresh Codespace if Terraform is missing. Commit work on an earlier branch before switching. If a pull conflicts, use `git merge --abort` and follow the next procedure.

#### If earlier work is unfinished

Start from the localized `lec07-start` tag and perform the rebuild in preparation item 3. This also works if Sync fork reports conflicts. Leave **Discard commits** alone to keep your work. The `-f` here refreshes the local copy of this tag if the course has moved it.

```bash
git fetch -f https://github.com/matsuolab/lecture-ai-engineering-2026-en.git tag lec07-start
git switch -c lec07 lec07-start
```

### STEP 1 — Sign in to AWS and verify the target (about 3 minutes)

On first use, create the `lecture-practical-ai-engineering` profile. Device code mode lets you open the sign-in page in your browser.

```bash
aws configure sso --use-device-code
```

| Prompt | Value |
|---|---|
| SSO session name | `aie-sso` |
| SSO start URL | `https://d-9567b5c296.awsapps.com/start` |
| SSO region | `ap-northeast-1` |
| SSO registration scopes | Press Enter for `sso:account:access` |
| After approving the device code | Continue to the remaining prompts |
| Default client Region | `us-east-1` |
| CLI default output format | `json` |
| Profile name | `lecture-practical-ai-engineering` |

The CLI selects the single account and `Student` role automatically. SSO is in Tokyo and the app is deployed in Northern Virginia. Open the displayed device URL and approve the code. For later sessions or an expired login:

```bash
aws sso login --use-device-code --profile lecture-practical-ai-engineering
```

Set the profile again in each new terminal:

```bash
export AWS_PROFILE=lecture-practical-ai-engineering
aws sts get-caller-identity
```

Confirm that `Account` matches your assigned account and that `Arn` contains `AWSReservedSSO_Student_`. Never paste the output into the submission or chat because the ARN includes your email. Test Bedrock:

```bash
aws bedrock-runtime converse \
  --model-id us.amazon.nova-lite-v1:0 \
  --messages '[{"role":"user","content":[{"text":"Hello"}]}]' \
  --query 'output.message.content[0].text' --output text
```

A line of text indicates success. If you see `AccessDeniedException` (account verification) or `ThrottlingException` (daily token limit), continue to STEP 2. See [shared Bedrock](#shared-bedrock).

### STEP 2 — Set up state and build the frontend (about 3 minutes)

Run from the repository root. Check that the account matches STEP 1 and check the generated `terraform/backend.hcl`.

```bash
./simplechat/scripts/setup-state-bucket.sh
```

```bash
cd simplechat/frontend
npm ci
npm run build
cd ../terraform
```

The script creates `simplechat-tfstate-<account-id>-<region>` with encryption, versioning and blocked public access. It reuses an existing bucket. Remote state survives Codespace deletion and is needed to manage and remove the resources. Git ignores `backend.hcl`, which contains the account ID. The build produces `simplechat/frontend/build/`.

### STEP 3 — Read the Terraform plan (about 3 minutes)

In `simplechat/terraform`, copy the example:

```bash
cp terraform.tfvars.example terraform.tfvars
```

Uncomment `allowed_account_ids` and set your own account so Terraform stops on a mismatch. Replace `you@example.com` in `allowed_emails` with your own email. Only listed users can sign in and sign-up is disabled. Leaving the example email causes validation to fail.

```hcl
allowed_account_ids = ["123456789012"]
allowed_emails      = ["your-name@example.ac.jp"]
```

Initialize the S3 backend and install the locked provider. Formatting succeeds silently. Validate and save the plan:

```bash
terraform init -backend-config=backend.hcl
terraform fmt -check
terraform validate
terraform plan -out=day7.tfplan
```

For one email expect `Plan: 36 to add, 0 to change, 0 to destroy.` Each extra address adds one resource. Find the CloudFront distribution, Cognito pool and user, and Lambda function. Check that `aws_iam_role_policy.chat_lambda_bedrock` allows `bedrock:InvokeModel`, `bedrock:InvokeModelWithResponseStream`, and `sts:AssumeRole` for the [shared role](#shared-bedrock). Stop on an unexpected deletion, replacement, broad permission, or wrong account.

5. Show the saved plan with account IDs and email addresses redacted:

```bash
terraform show -no-color day7.tfplan | sed -E 's/[0-9]{12}/<ACCOUNT_ID>/g; s/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+/<EMAIL>/g'
```

Use this redacted output for anything copied from a plan, including homework. The original plan output can expose IDs and emails in refresh lines, outputs, and Cognito resources. Check that the substitutions are visible before sharing. For the exercise copy only the block from `# aws_lambda_function.chat will be created` through its closing brace. Inspect the function name, runtime, `MODEL_ID`, `SHARED_BEDROCK_ROLE_ARN`, and timeout.

### STEP 4 — Apply and get the public URL (about 5 minutes)

```bash
terraform apply day7.tfplan
terraform output
```

For one user expect `Apply complete! Resources: 36 added, 0 changed, 0 destroyed.` CloudFront takes about 3–5 minutes. The listed users receive an invitation email. Record the final apply line and `cloudfront_distribution_id`. Open `cloudfront_url` yourself and keep it out of your submission.

```text
api_gateway_url = "https://xxxxxxxxxx.execute-api.us-east-1.amazonaws.com/prod/"
aws_account_id = "123456789012"
aws_region = "us-east-1"
chat_api_endpoint = "https://xxxxxxxxxx.execute-api.us-east-1.amazonaws.com/prod/chat"
chat_lambda_function_name = "simplechat-chat"
cloudfront_distribution_id = "EXXXXXXXXXXXXX"
cloudfront_url = "https://dxxxxxxxxxxxxx.cloudfront.net"
model_id = "us.amazon.nova-lite-v1:0"
user_pool_client_id = "xxxxxxxxxxxxxxxxxxxxxxxxxx"
user_pool_id = "us-east-1_xxxxxxxxx"
website_bucket_name = "simplechat-web-xxxxxxxxxxxxxxxxxxxxxxxxxx"
```

Applying the saved plan applies only the reviewed changes. Terraform rejects it with `Saved plan is stale` if state changed afterward.

### STEP 5 — Verify sign-in, answers, and logs (about 5 minutes)

1. Open `cloudfront_url`. Find the email **simplechat: temporary password** and its temporary password.
2. Enter **Email** and **Password**, then select **Sign in**. Set and confirm a new password of at least eight characters containing uppercase, lowercase and digits.
3. Ask a short question and verify that an answer arrives.
4. From the terminal call the API before sign-in. Expect 401 from API Gateway's Cognito authorizer. Lambda does not run for that request.

```bash
curl -i -X POST "$(terraform output -raw chat_api_endpoint)" \
  -H 'Content-Type: application/json' \
  -d '{"message":"hello","conversationHistory":[]}'
```

5. Check Lambda logs for the signed-in call:

```bash
aws logs tail "/aws/lambda/$(terraform output -raw chat_lambda_function_name)" --since 10m \
  --filter-pattern '?"Using model" ?"Bedrock response" ?REPORT'
```

Copy only the shown lines into `answer.md`. `Using model:` gives the model, `Bedrock response:` contains `usage` with input/output token counts, and `REPORT` shows execution time and memory. Check spam for missing invitations. Temporary passwords expire after seven days. See [troubleshooting](#troubleshooting) to resend one. The page has no **Create Account** tab.

### STEP 6 — Record and submit (about 2 minutes)

Fill the exercise section of [answer.md](answer.md) with your plan, apply, curl, and logs from STEP 3–5. Use `git status` to check only that file changed. Git ignores `terraform.tfvars` and `backend.hcl`.

```bash
cd ../..
git status
git add lectures/07/answer.md
git commit -m "Lecture 07 exercise"
git push -u origin lec07
```

Open a PR from `lec07` to `main` within your own fork. Submit partial work if needed and push any continuation to the same branch. Keep AWS resources for [homework](#homework).

<a id="cleanup"></a>

### Cleanup

After submitting your homework, clean up when you finish with AWS. This permanently removes the app and state. Starting again requires STEP 2. Record results in the cleanup section and push. For delayed cleanup, submit the planned date and update the same branch when done. Charges continue until cleanup. Keep the app URL private.

Review the destroy plan and confirm with `yes` only for your resources. CloudFront removal can take 3–10 minutes.

```bash
cd simplechat/terraform
terraform plan -destroy
terraform destroy
```

When Terraform reports `Destroy complete!`, with 36 resources for the base app with one email, remove the state bucket. The script requires you to type the displayed bucket name and refuses removal while resources remain in state. If homework added resources, the total can be higher.

```bash
cd ../..
./simplechat/scripts/delete-state-bucket.sh
```

Verify in the AWS console that S3, CloudFront, Lambda, API Gateway, Cognito, and CloudWatch Logs resources are gone. If you saved a Gemini secret, also follow [Gemini step 4](#gemini). Stop the Codespace with **Stop Current Codespace**.

<a id="new-codespace"></a>

### Resume in a new Codespace

S3 keeps your state. Configure SSO first if needed, then run from the repository root:

```bash
aws sso login --use-device-code --profile lecture-practical-ai-engineering
export AWS_PROFILE=lecture-practical-ai-engineering
aws sts get-caller-identity
./simplechat/scripts/setup-state-bucket.sh
cd simplechat/frontend && npm ci && npm run build && cd ../terraform
cp terraform.tfvars.example terraform.tfvars
terraform init -backend-config=backend.hcl
terraform plan
```

Re-enter your earlier account, email, and model settings in the ignored `terraform.tfvars`. Run the plan again afterward and expect `No changes.` if everything matches.

<a id="shared-bedrock"></a>

### Shared Bedrock

This fallback is temporary for Lecture 07 only. The shared role expires after the homework deadline. Lambda tries your Bedrock account first. Only account-verification `AccessDeniedException` or a zero daily token allowance `ThrottlingException` triggers the configured `shared_bedrock_role_arn`. A warm Lambda instance then continues with the shared role. Add `?Switching` to the log filter to see the switch.

Only Amazon Nova models such as `us.amazon.nova-lite-v1:0` and `us.amazon.nova-micro-v1:0` are available through the shared role. Other models can produce 500. Participants share the quota, so retry after a pause if a 429 appears in logs. Do not rely on this role for later projects. Calls can return 500 after the role expires if your own Bedrock is still unavailable.

<a id="troubleshooting"></a>

### Troubleshooting

When asking for help, share the error with account IDs, tokens and passwords removed.

| Symptom | What to check |
|---|---|
| Terraform not found | Use **Rebuild Container** |
| SSO token expired | Re-run SSO login with your class profile |
| Credentials unavailable | Set `AWS_PROFILE=lecture-practical-ai-engineering` again |
| AWS account ID not allowed | Compare `allowed_account_ids` with your STS account |
| Backend initialization required | Run STEP 2 if `backend.hcl` is missing, then Terraform init |
| Missing `frontend/build/index.html` | Build the UI in STEP 2 |
| State lock error | Wait for the other Terraform operation |
| Missing or expired invitation | Check spam, then run Cognito `admin-create-user` with `--message-action RESEND`, your `user_pool_id` and your email. See the app README |
| Incorrect username or password | Check the email against `allowed_emails` and the password. Plan and apply after editing the allowlist |
| 500 or intermittent 500 | Check Lambda's `Error:` for model ID/permission, or `ThrottlingException` for shared quota |
| Unexpected delete or replacement | Stop before apply and inspect `git diff` and the affected resources |

For isolated API Gateway and Lambda tests see [the app README](../../simplechat/README.md).

<a id="homework"></a>

## Homework — Work through the levels in order

Follow **Basic → Implementation → Advanced 1 → Advanced 2** and submit what you completed. After documenting Implementation and Advanced 1, revert their changes before moving on. Advanced 2 starts from the Basic baseline. After your last level, submit and [clean up](#cleanup) when done with AWS.

### Basic

Complete STEP 5. Record the time, model, token counts and execution time from logs. Explain who can see the page, call the API, or sign up and what requires login. Map the architecture roles to the resources shown by `terraform state list`.

Estimate monthly inference at assumed usage, for example 100 users × 10 questions × 20 days = 20,000 calls. Use per-call tokens from `usage` and the model shown by `terraform output model_id`. Ongoing conversation adds history to input. Using [Bedrock rates](https://aws.amazon.com/bedrock/pricing/), multiply the call count by input tokens × input rate plus output tokens × output rate per call. Lambda, API Gateway, CloudFront, S3 and logs add charges. Estimate before free-tier discounts and check eligibility separately.

### Implementation

Change one thing, read the plan, redeploy, and compare the same question before and after. Examples: `model_id` to `us.amazon.nova-micro-v1:0` changes `MODEL_ID` in place, `maxTokens` or `temperature` in `index.py` changes `source_code_hash`, and a frontend text change with a new build replaces hashed assets and updates `index.html`. Stop if the bucket or distribution would be replaced. For models outside Nova, verify permissions, API format and pricing.

```bash
cd simplechat/terraform
terraform plan -out=day7.tfplan
terraform apply day7.tfplan
```

Record the reason, redacted plan, result, and rollback. Use `git diff` and restore the relevant tracked files. Restore `terraform.tfvars` manually. Plan and apply again before Advanced 1.

### Advanced 1 — Switch the LLM endpoint

Change `invoke_bedrock(...)` in `simplechat/lambda/index.py`. Gemini is the simplest option because you already have `GEMINI_API_KEY`. Other destinations include an API like OpenAI, or a local LLM like Ollama via ngrok with authentication. Check authentication, limits, pricing, and for local hosting, memory/speed and shutdown. First test a minimal request, then update code, redeploy and compare the same question.

For failures check URL/HTTPS (404 or connection failure), credentials (401/403), JSON (400/422), response format (empty or parse error), quota (429), and latency (Lambda 30 s by default, API Gateway 29 s limit).

<a id="gemini"></a>

#### Connect to Gemini

1. Send one request from Codespaces:

```bash
curl -s "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent" \
  -H "x-goog-api-key: $GEMINI_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"contents":[{"role":"user","parts":[{"text":"Tell me the story of Momotaro in three lines."}]}]}'
```

Read the answer at `candidates[0].content.parts[0].text` and token counts in `usageMetadata`.

2. Compare Bedrock's `invoke_model` and IAM role with Gemini's `generateContent` and `x-goog-api-key`. Convert `messages` to `contents`, `content` to `parts`, and `assistant` to `model` only when sending requests to Gemini. Keep `conversationHistory` with the existing frontend contract. Convert `inferenceConfig/maxTokens` to `generationConfig/maxOutputTokens`. Map the output text and token counts. Python's `urllib.request` works with the existing package. A third-party library must be packaged with Lambda. Set `MODEL_ID` through `model_id = "gemini-3.5-flash-lite"`.

3. Store the key through AWS CLI. Terraform variables and `aws_secretsmanager_secret_version` would store plaintext in state even with `sensitive = true`.

```bash
aws secretsmanager create-secret --name simplechat/gemini-api-key --secret-string "$GEMINI_API_KEY"
```

In `lambda.tf` read only metadata with `data "aws_secretsmanager_secret"`. Grant `secretsmanager:GetSecretValue` for that secret alone. Pass its ARN in the environment. In `index.py`, read `boto3.client("secretsmanager").get_secret_value(SecretId=...)["SecretString"]` and cache it globally as with Bedrock. Review IAM and Lambda code/environment differences before apply. You may remove unused Bedrock permissions.

4. Delete the secret after [cleanup](#cleanup). Terraform does not manage it. It costs about USD 0.40 per month while stored.

```bash
aws secretsmanager delete-secret --secret-id simplechat/gemini-api-key --force-delete-without-recovery
```

Keep the key out of code and Git. Other allowed users consume your API quota. Gemini free-tier inputs may be used for service improvements, so exclude personal or confidential information. Lambda requests can still hit 429. Record observed failures and the evidence for your fix.

<a id="restore-bedrock"></a>

#### Restore Bedrock before Advanced 2

Restore `simplechat/lambda/index.py`, `simplechat/terraform/lambda.tf` and other relevant changes after reviewing the diff. Use `git restore --source=<commit> <file>` if committed. Restore `model_id = "us.amazon.nova-lite-v1:0"` by hand. Check the saved plan for removal of Secrets Manager permission and Lambda code/environment changes. If the added permission was a separate resource, expect one destroy. Apply and verify the browser response and `Using model:`. Record the result under Advanced 1 and remove the secret at final cleanup.

<a id="blue-green"></a>

### Advanced 2 — Switch and roll back with Blue/Green

Keep the current immutable version (Blue) while preparing Green. A canary sends a small share to Green. A Lambda alias `live` can point to a primary version and route some traffic to another. Point API Gateway to the alias so switching requires no frontend changes.

```text
Browser → API Gateway → live alias ─┬→ Version 1 (Blue) 90%
                                   └→ Version 2 (Green) 10%
```

Start at the Basic baseline. Check that `git status` shows no edits under `simplechat/`, the default Nova Lite model is set, and Terraform reports `No changes.`. Complete 2-1 yourself before 2-2. For each stage save `day7.tfplan`, review it and apply only that file. Use the redacted STEP 3 output for submissions.

#### 2-1 — Perform the switch and rollback yourself

1. Enable `publish = true` on `aws_lambda_function.chat`. Put the following in `lambda_alias.tf`. Add the variables and output to `variables.tf` and `outputs.tf`. In `api_gateway.tf`, change the integration `uri` to `aws_lambda_alias.live.invoke_arn` and add `qualifier = aws_lambda_alias.live.name` to `aws_lambda_permission.api_gateway`.

```hcl
resource "aws_lambda_alias" "live" {
  name             = "live"
  function_name    = aws_lambda_function.chat.function_name
  function_version = coalesce(var.stable_version, aws_lambda_function.chat.version)

  # Route traffic to the newest version only when canary_weight is greater than zero.
  dynamic "routing_config" {
    for_each = var.canary_weight > 0 ? [1] : []
    content {
      additional_version_weights = {
        (aws_lambda_function.chat.version) = var.canary_weight
      }
    }
  }

  lifecycle {
    precondition {
      condition     = var.canary_weight == 0 || (var.stable_version != null && var.stable_version != aws_lambda_function.chat.version)
      error_message = "When canary_weight is greater than zero, set stable_version to an earlier version."
    }
  }
}
```

```hcl
variable "stable_version" {
  description = "Primary version (Blue) for the live alias. A null value uses the latest version."
  type        = string
  default     = null
}

variable "canary_weight" {
  description = "Fraction routed to the latest version (Green), from 0 inclusive to 1 exclusive."
  type        = number
  default     = 0

  validation {
    condition     = var.canary_weight >= 0 && var.canary_weight < 1
    error_message = "canary_weight must be greater than or equal to 0 and less than 1."
  }
}

output "chat_lambda_latest_version" {
  value = aws_lambda_function.chat.version
}
```

Expect 3 additions, 3 changes and 2 deletions (permission and deployment replacement). Apply and read `terraform output chat_lambda_latest_version`. Use the actual version numbers if they differ from 1 and 2. Verify a chat answer. Allow 1–2 minutes for permission propagation if you see 500.

2. Before Green, record acceptance criteria like zero errors, latency at most twice Blue's, and relevant, complete answers. Decide what to do with fewer than three Green samples.

3. Change the existing model line and add two settings. Keep `allowed_account_ids`. A duplicate model line triggers `Attribute redefined`. Make only one Green change.

```hcl
model_id       = "us.amazon.nova-micro-v1:0" # Replace the existing line.
stable_version = "1"                         # Use the version number from step 1.
canary_weight  = 0.1
```

Expect zero additions, two changes (Lambda and alias), and zero deletions.

4. Invoke 30 times and count `ExecutedVersion`:

```bash
FN=$(terraform output -raw chat_lambda_function_name)
for i in $(seq 1 30); do
  aws lambda invoke --function-name "${FN}:live" \
    --cli-binary-format raw-in-base64-out \
    --payload '{"body":"{\"message\":\"Hello\",\"conversationHistory\":[]}"}' \
    --query ExecutedVersion --output text /dev/null
done | sort | uniq -c
```

```bash
aws logs tail "/aws/lambda/${FN}" --since 10m \
  --filter-pattern '?"Using model" ?"Bedrock response" ?REPORT ?Error'
```

Read the log stream's version and compare `Using model:` and `REPORT Duration` across versions. Exclude cold starts with `Init Duration` for the latency comparison. A 10% weight gives roughly 1–6 of 30 calls. Repeat if you need more Green samples. Decide against your criteria.

5. Set `stable_version = "2"`, `canary_weight = 0`. Review the single alias change, removal of `routing_config`, and confirm all invocations reach version 2.
6. Roll back to `stable_version = "1"` and measure the time. Version 1 still has Nova Lite even if the variables now say Nova Micro. Subsequent code changes publish a new version while the alias still points to Blue.
7. In an emergency an alias can be changed directly. Observe the drift and decide whether code or deployed state should be authoritative. Record and reconcile it.

```bash
aws lambda update-alias --function-name "${FN}" --name live --function-version 2
terraform plan
```

#### 2-2 — Let AI assist with human approval

Repeat deployment, canary and switch using an agent that asks before executing commands, such as Copilot agent mode, Gemini CLI or Claude Code. Keep automatic approval off. At the deployment checkpoint inspect the target (with ID hidden), plan counts, affected resources and replacements. After the canary, inspect counts, errors, latency, and the proposed decision. Before switching or rolling back, inspect the saved plan and verify the final routing afterward.

Adapt the example with a different Green change and criteria:

```text
Help me deploy the simplechat Lambda with Blue/Green routing through the live alias. Work in simplechat/terraform and follow section 2-1 of lectures/07/problem.md.

Green change: <example: set maxTokens to 16 so an answer is truncated>
Acceptance criteria: <example: zero errors, latency at most twice Blue, no truncation (stopReason is not max_tokens)>

Stop and report before applying Green, after measuring the canary, and before applying a switch or rollback. Wait for my explicit approval each time. Report the plan, then a table of version counts, errors and latencies with a justified recommendation. Apply only the plan file I approved. Keep -auto-approve off. Avoid terraform destroy, state commands, force-unlock and AWS settings changes. Edit only terraform.tfvars and the files needed for Green. Leave account IDs, emails and tokens out of reports. Stop and ask if anything differs from expectations.
```

The AI has your AWS permissions. Review commands and raw output yourself at each approval. Counts can look fine even when `maxTokens = 16` truncates a typical 30–50-token answer. Inspect the text and `stopReason` and request additional checks where needed. Record the AI, prompt, three reports and decisions, mistakes or rule violations, and differences from 2-1.

### Submit homework

Fill [answer.md](answer.md) with progress, work, results and questions by level. State what you verified yourself and where you used AI. Push to the same `lec07` branch.

## References

- [Terraform workflow](https://developer.hashicorp.com/terraform/intro/core-workflow)
- [S3 backend](https://developer.hashicorp.com/terraform/language/backend/s3)
- [AWS provider](https://registry.terraform.io/providers/hashicorp/aws/latest/docs)
- [AWS CLI SSO](https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-sso.html)
- [Bedrock pricing](https://aws.amazon.com/bedrock/pricing/)
- [Gemini text generation](https://ai.google.dev/gemini-api/docs/text-generation)
- [Gemini rate limits](https://ai.google.dev/gemini-api/docs/rate-limits)
- [Secrets Manager](https://docs.aws.amazon.com/secretsmanager/latest/userguide/create_secret.html)
- [Lambda versions](https://docs.aws.amazon.com/lambda/latest/dg/configuration-versions.html)
- [Lambda alias routing](https://docs.aws.amazon.com/lambda/latest/dg/configuring-alias-routing.html)
- [Terraform Lambda alias](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/lambda_alias)
- [Rebuild a Codespace](https://docs.github.com/en/codespaces/developing-in-a-codespace/rebuilding-the-container-in-a-codespace)
