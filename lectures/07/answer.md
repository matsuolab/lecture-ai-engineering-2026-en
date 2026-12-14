# Lecture 07 answers

## Exercise

### Preparation — Codespaces and branch

I worked in my GitHub fork on the `lec07` branch, using the GitHub Codespaces workspace at `/workspaces/lecture-ai-engineering-2026-en`. The development container was rebuilt/refreshed for this lecture, and I checked the command-line tooling before deploying. The recorded environment included Terraform 1.17.2, AWS CLI 2.43.7, Node.js 26.15.0 and Python 3.12. The deployed Lambda runtime, specified separately in Terraform, was Python 3.14.

The earlier exercise and the later experimental changes were performed on the same branch. Terraform variables containing account-specific settings, backend configuration, plans and locally retained experimental evidence were kept outside the intended Git submission.

### STEP 1 — AWS SSO and account verification

I authenticated through AWS IAM Identity Center using the named CLI profile `lecture-practical-ai-engineering`, then checked the active AWS principal with `aws sts get-caller-identity`. The assigned `Student` role and AWS account were compared with the account allowlist used by Terraform. The application's deployment region was `us-east-1`; the IAM Identity Center session was configured independently. Account IDs, session ARNs and email addresses have been omitted here.

```bash
export AWS_PROFILE=lecture-practical-ai-engineering
export AWS_REGION=us-east-1
aws sts get-caller-identity  # examined locally; output omitted
```

The initial direct Bedrock check encountered a `ThrottlingException` associated with the assigned account's token allowance. This did not demonstrate that model inference was available directly from that account. Later, after deployment, the application successfully used the temporary academic shared Bedrock role as a fallback for the supported Amazon Nova Lite model. That fallback and its observed token usage are documented under STEP 5 and Basic. The SSO identity was subsequently rechecked before the Codex-assisted experiments; the SSO sign-in email itself was not independently established and was not inferred from the role ARN.

### STEP 2 — Terraform remote state and frontend build

I prepared the remote Terraform backend using the course's `setup-state-bucket.sh` workflow. The resulting separate S3 state bucket was configured with server-side encryption, versioning and blocked public access. Its bucket name contains account-specific information and is intentionally omitted. The generated `simplechat/terraform/backend.hcl` was kept out of Git, and Terraform was initialized against the S3 backend.

```bash
# Setup workflow; resource identifiers and script output omitted
./simplechat/scripts/setup-state-bucket.sh
terraform -chdir=simplechat/terraform init -backend-config=backend.hcl
```

The React/Vite frontend dependencies were prepared and the production frontend was built for upload to the private website S3 bucket through Terraform. The original standalone npm build output is not reproduced here; the later successful CloudFront load and Cognito sign-in verify that the deployed frontend was usable. The remote state was retained across the Implementation, provider-switch and Blue/Green experiments, which allowed the same resources to be updated and rolled back without recreating the full baseline.

### STEP 3 — Terraform plan

Final plan result:

```text
Plan: 36 to add, 0 to change, 0 to destroy.
```

Redacted Lambda block from the initial saved plan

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
      + source_code_hash               = "OZUYdWTn93WAC3ad9OnY5qIGAAa28ReDmIdpKWE5MZE="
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
              + "SHARED_BEDROCK_ROLE_ARN" = "[redacted]"
            }
        }

      + ephemeral_storage (known after apply)

      + logging_config (known after apply)

      + tracing_config (known after apply)
    }
```

The deployment was restricted to the assigned academic AWS account through `allowed_account_ids`. The plan was reviewed before applying it, and no resource deletions or replacements were proposed.

### STEP 4 — Terraform apply

```text
Apply complete! Resources: 36 added, 0 changed, 0 destroyed.

cloudfront_distribution_id = "[redacted]"
```

The application infrastructure was successfully provisioned in `us-east-1`. The deployment included CloudFront, S3, Cognito, API Gateway, Lambda, IAM roles and policies, and CloudWatch Logs.

### STEP 5 — Authentication and Lambda verification

Unauthenticated API request:

```text
HTTP/2 401
{"message":"Unauthorized"}
```

The API correctly rejected the request without a Cognito authorization token.

CloudWatch excerpts in UTC. The Bedrock lines retain only the stop reason and usage. Request identifiers are masked.

```text
2026-12-13T21:22:15.264000+00:00 Using model:  us.amazon.nova-lite-v1:0
2026-12-13T21:22:18.010000+00:00 Bedrock response: {"stopReason": "end_turn", "usage": {"inputTokens": 1, "outputTokens": 87, "totalTokens": 88, "cacheReadInputTokenCount": 0, "cacheWriteInputTokenCount": 0}}
2026-12-13T21:22:18.025000+00:00 REPORT RequestId: [redacted]	Duration: 4647.16 ms	Billed Duration: 4990 ms	Memory Size: 128 MB	Max Memory Used: 92 MB	Init Duration: 342.81 ms
2026-12-13T21:23:51.969000+00:00 Using model:  us.amazon.nova-lite-v1:0
2026-12-13T21:23:55.537000+00:00 Bedrock response: {"stopReason": "max_tokens", "usage": {"inputTokens": 104, "outputTokens": 512, "totalTokens": 616, "cacheReadInputTokenCount": 0, "cacheWriteInputTokenCount": 0}}
2026-12-13T21:23:55.539000+00:00 REPORT RequestId: [redacted]	Duration: 3581.98 ms	Billed Duration: 3582 ms	Memory Size: 128 MB	Max Memory Used: 92 MB
```

### Observations and questions

The deployment completed without Terraform errors. The Cognito authentication flow worked, the application was accessible through CloudFront, and authenticated requests returned LLM-generated answers.

Direct invocation of Amazon Bedrock initially produced a `ThrottlingException` related to the daily token allowance. The Lambda function successfully detected this condition and switched to the temporary shared Bedrock role provided for Lecture 07.

A second request succeeded without logging another role switch. Its response reached the configured output limit of 512 tokens, resulting in `stopReason: max_tokens`.

The fallback restored access. A successful invocation alone did not establish answer quality.

### STEP 6 — Recording and GitHub submission

The initial STEP 3–5 outputs were preserved and subsequently incorporated into this consolidated `answer.md` alongside the homework results. During the manual and Codex-assisted exercises I deliberately deferred the final Git commit, push and pull request so that the historical results and actual cleanup output could be published together. **At the time of this document version, STEP 6 publication has not yet occurred**; no commit hash, push confirmation or PR URL is claimed.

The intended publication is one reviewed commit on `lec07`, pushed to my fork, followed by a pull request from `lec07` to `main` **within that fork**, not against the course's upstream repository. The official course workflow recommends submitting before cleanup. In this instance, cleanup was performed before publication to incorporate the actual deletion results into one consolidated final commit; no claim about deadline compliance is made. Git commit, push and PR results remain pending at the time this file was prepared.

## Homework

- **Progress** — Basic, Implementation, Advanced 1 and both Advanced 2 exercises completed. The final canary was rejected and rolled back. AWS cleanup was executed and recorded; GitHub publication remains pending.
- **Work performed** — Deployed the authenticated app, compared generation limits and providers, then tested a model switch and a supervised release with a deliberately restrictive output limit.

### Basic results

**Operation**

The deployed system follows this architecture:

The browser loads static assets from `aws_cloudfront_distribution.website`, backed by the private `aws_s3_bucket.website`. The browser signs in through `aws_cognito_user_pool.chatbot` and sends the resulting token to `aws_api_gateway_rest_api.chatbot`. The Cognito authorizer protects the chat method. Its proxy integration invokes `aws_lambda_function.chat`, which calls Bedrock under the Lambda execution role. Advanced 2 later changed the integration to invoke the qualified alias.

CloudWatch Logs recorded backend execution and inference metrics while the app was deployed. Terraform state was stored separately in an encrypted, versioned S3 bucket, which was subsequently removed during final cleanup.

The initial deployment created 36 managed resources. `terraform state list` contained 44 entries, comprising 36 managed resources and eight data sources.

**Access and security**

The frontend is publicly reachable through CloudFront, but access to the chat functionality requires authentication.

Amazon Cognito manages the permitted user accounts. Public self-registration is disabled, and only provisioned users from the configured allowlist can sign in.

API Gateway uses a Cognito authorizer for `POST /chat`. An unauthenticated request returned HTTP 401 and was rejected before invoking Lambda.

The frontend S3 bucket blocks public access, while CloudFront accesses its content through Origin Access Control.

The role policy grants `bedrock:InvokeModel`, `bedrock:InvokeModelWithResponseStream` and `sts:AssumeRole` for the shared role. The Lambda IAM role permits Bedrock invocation and temporary assumption of the academic shared role. The baseline Bedrock invocation policy uses a wildcard resource, which is appropriate to review and restrict further in a production-oriented deployment.

**Measured inference behavior**

| Metric | Request 1 | Request 2 |
|---|---:|---:|
| Input tokens | 1 | 104 |
| Output tokens | 87 | 512 |
| Total tokens | 88 | 616 |
| Lambda duration | 4647.16 ms | 3581.98 ms |
| Stop reason | end_turn | max_tokens |

The first invocation recorded a cold-start initialization of 342.81 ms. The second invocation did not report an additional initialization.

The second response was truncated at the configured `maxTokens` limit of 512. Some factual claims in its generated content also appeared unreliable, motivating further quality-oriented evaluation.

**Monthly inference cost estimate**

Assumed workload:

100 users × 10 questions per day × 20 days = 20,000 requests per month.

Reference pricing assumptions for Amazon Nova Lite:

- Input: USD 0.06 per million tokens.
- Output: USD 0.24 per million tokens.

Using Request 1:

20,000 × ((1 × 0.06 + 87 × 0.24) / 1,000,000) = **USD 0.4188/month**.

Using Request 2:

20,000 × ((104 × 0.06 + 512 × 0.24) / 1,000,000) = **USD 2.5824/month**.

These estimates assume identical token consumption on every request. Actual costs depend on request length, conversation history, model pricing and service usage.

The calculation excludes Lambda, API Gateway, CloudFront, S3, CloudWatch Logs and applicable free-tier conditions. The observed model requests used the shared academic role, so these estimates do not establish actual Bedrock charges to the student's AWS account.

### Where AI was used and what I verified myself

AI assistance was used to interpret AWS and Terraform errors, organize troubleshooting steps, review infrastructure configuration, analyze CloudWatch measurements, calculate illustrative costs and structure the exercise documentation.

During the initial exercise I independently executed the AWS CLI, npm, Terraform and Git commands. I reviewed the deployment plan; verified the Cognito sign-in flow in the browser, submitted chat requests, tested unauthenticated API access and inspected the actual CloudWatch results.

The reported deployment counts, HTTP status codes, token usage, execution times and fallback behavior are based on observed tool outputs rather than assumed results.

### Observations and questions

The experiment demonstrated the distinction between successful infrastructure deployment and functional application verification.

The shared Bedrock role allowed the chatbot to operate despite a token-quota restriction in the assigned AWS account. However, this temporary dependency may not remain available after the course deadline.

The difference between a short greeting and a longer response also demonstrates why realistic request distributions and conversation histories matter for latency and cost estimates.

### Implementation

I changed only `inferenceConfig.maxTokens` in `simplechat/lambda/index.py` from 512 to 1024. The earlier truncation motivated a controlled comparison. Both calls used the same Spanish request for at least three sentences and the main risks for each of eight stages of a production ML system, from data collection to retraining.

The saved deployment and rollback plans each showed `Plan: 0 to add, 1 to change, 0 to destroy.` Both updated the code hash of `aws_lambda_function.chat` in place. The frontend and API stayed unchanged.

| Nova Lite limit | UTC on 2026-12-13 | Input | Output | Characters | Lambda duration | Stop reason |
|---|---|---:|---:|---:|---:|---|
| 512 | 21:37:53 | 58 | 512 | 2525 | 3109.36 ms | max_tokens |
| 1024 | 21:42:10 | 58 | 743 | 3604 | 10395.49 ms | end_turn |

The higher ceiling allowed this answer to finish. It also produced more billable output and took longer in this pair of calls. One observation per setting cannot isolate the effect of length on latency. I restored 512 and redeployed the original code before the provider experiment.

### Advanced 1 — Gemini and restoration

I tested `gemini-3.5-flash-lite` through the HTTPS `generateContent` endpoint. The adapter mapped history to user and model entries in `contents`, sent text in `parts` and extracted the first candidate's text parts, finish reason and usage. Lambda retrieved the API key through a scoped `secretsmanager:GetSecretValue` grant, cached it and sent it in the `x-goog-api-key` header. Terraform referenced secret metadata. The key stayed outside the code and Terraform variables.

- **Deployment** — `Plan: 1 to add, 1 to change, 0 to destroy.` The temporary IAM policy and Lambda code/environment were the only affected resources.
- **Minimal request** — HTTP 200, success, “OK”, 6 prompt tokens, 1 candidate token, STOP. Duration was 8794.60 ms with 355.07 ms initialization.
- **Same Spanish question** — At a 1024 limit, Gemini returned 4998 characters and 1020 candidate tokens in 3850.55 ms. MAX_TOKENS and the unfinished text showed truncation. Nova Lite finished with 743 output tokens at that ceiling. Tokenizers differ and these individual durations do not establish a provider ranking.
- **Browser** — Cognito sign-in and the Gemini reply worked. Static Bedrock labels remained in the frontend. No separate Gemini authentication failure was documented. A shorter requested answer or a larger supported limit could address truncation, but neither was tested here.
- **Restoration** — `Plan: 0 to add, 1 to change, 1 to destroy.` The original Lambda code hash was restored, the secret reference and temporary IAM policy removed and the follow-up plan showed no changes. At 22:14:45 UTC the log showed `Using model: us.amazon.nova-lite-v1:0`. The verification call finished with end_turn. The separately created secret was retained through Advanced 2 and its force-deletion request was accepted during final cleanup.

### Advanced 2

#### 2-1 — Manual Blue/Green deployment

I enabled Lambda publishing, added the live alias, qualified the API Gateway permission and routed the integration through the alias. A stable version pins Blue. A positive weight routes a fraction to the latest published version. The precondition prevents using that same version as both targets.

| Saved plan | Add | Change | Destroy | Effect |
|---|---:|---:|---:|---|
| Blue | 3 | 3 | 2 | Create live on Nova Lite v1, replace the permission and API deployment |
| Canary | 0 | 2 | 0 | Publish Nova Micro v2 and give it 10% |
| Promotion | 0 | 1 | 0 | Move live to v2 without weights |
| Rollback | 0 | 1 | 0 | Return live to v1 |
| Drift reconciliation | 0 | 1 | 0 | Restore the declared v1 target |

**Final summary lines from the original saved plans**

```text
Blue deployment
Plan: 3 to add, 3 to change, 2 to destroy.

Canary
Plan: 0 to add, 2 to change, 0 to destroy.

Promotion
Plan: 0 to add, 1 to change, 0 to destroy.

Rollback
Plan: 0 to add, 1 to change, 0 to destroy.

Drift reconciliation
Plan: 0 to add, 1 to change, 0 to destroy.
```

**Criteria before Green.** Require zero application errors, at least three Green calls, relevant and complete answers, no unexpected truncation and warm latency within twice Blue. Repeat sampling if fewer than three Green calls arrive. The initial four warm Blue calls had a median of 710.54 ms. The recorded preliminary threshold was 1421.07 ms.

| 30 calls with “Hello” | Count | Errors | end_turn | Warm samples | Warm median |
|---|---:|---:|---:|---:|---:|
| Blue v1 | 26 | 0 | 26 | 26 | 602.66 ms |
| Green v2 | 4 | 0 | 4 | 3 | 420.52 ms |

I excluded the 5297.72 ms Green cold start. All four Green greetings were relevant and complete. The observed warm median was about 30% lower than concurrent Blue. I approved a lab promotion given those criteria and the narrow scope of the greeting. All three promotion checks succeeded on v2.

**Timed rollback.** Changing only the alias restored the immutable Nova Lite v1 even though the model variable still selected Micro. Apply took 6.784 seconds. Verified recovery took 13.828 seconds including a successful v1 invocation.

**Controlled drift.** An out-of-band change sent live to v2 while Terraform still specified v1. The plan isolated the alias. I treated the reviewed configuration as authoritative, reconciled to v1 and confirmed a clean plan.

#### 2-2 — AI-assisted Blue/Green deployment

**Agent and prompt summary.** I asked Codex to verify the target and baseline, prepare saved plans, wait for my deployment decisions, keep Nova Micro fixed, reduce only the output limit to 16 and assess up to 30 calls. I required hidden identifiers, no automatic approval, separate technical and quality checks and no promotion or rollback without my decision.

**Redacted excerpts from my Codex instructions** (translated from Spanish)

> I authorize only the preparation of Green and its Terraform plan. I do not yet authorize applying changes in AWS. […] Stop when finished. Request my explicit approval before deploying Green.
>
> I authorize only the application of the saved plan […] and the controlled evaluation of the canary. […] If any check fails, stop without applying. […] Do not use `-auto-approve` or `-lock=false`.
>
> Stop after Report B2. Do not promote, roll back, restore code or deploy again without my next explicit approval.

**Deployment report and decision.** A0 checked the allowed account, region and Cognito user. The SSO login email could not be independently established. I approved A1's alias-only plan (0/1/0 in add/change/destroy order). A2 established v2 as Blue at 512 tokens. Three probes ended normally with 52, 54 and 54 output tokens. The two warm durations averaged 509.63 ms. B1 proposed 0/2/0, updating the Lambda code and alias with no model or permission changes. I approved that plan. Codex verified its digest and deployed v3 at 10%.

**Canary report and decision.** The same empty-history event was used for the baseline, canary and recovery checks.

> In 45 to 60 words, explain why a Lambda canary release sends only a small percentage of traffic to a new version, name two metrics to monitor, and describe how to roll back using the alias.

| B2 result | Blue v2 | Green v3 |
|---|---:|---:|
| Configured share | 90% | 10% |
| Observed calls | 24 | 6 |
| HTTP 200 and application success | 24 | 6 |
| Warm calls | 22 | 5 |
| Warm mean duration | 604.64 ms | 393.57 ms |
| Input tokens per call | 46 | 46 |
| Output tokens | 52–64 | 16 |
| end_turn / max_tokens | 24 / 0 | 0 / 6 |

I rejected promotion. Green passed the zero-error, minimum-three-sample and 1019.25 ms warm mean criteria. It failed completeness and the ban on unexpected truncation. All six responses stopped at “to a new” before giving the metrics or rollback steps. The faster result came with unusable answers. Blue finished all responses, although suggestions such as renaming a version were inaccurate. The sample split is consistent with probabilistic routing. These small samples do not establish tail latency.

**Switch decision and rollback report C.** I authorized only a plan that removed the v3 weight. Codex checked the generated plan against that condition and applied it with locking. The result was 0 added, 1 changed and 0 destroyed. Live returned to 100% v2. Three calls executed v2 with HTTP 200, success and complete end_turn answers (59, 53 and 61 output tokens). The plan returned exit code 0. Restoring the local source to 512 afterward without publishing leaves a possible code difference against the latest v3 package. That expected difference is separate from the external alias drift in 2-1.

**Supervision and limitations.** I reviewed reports, authorized the saved Blue and Green plans, judged the canary and specified the rollback condition. Codex executed the AWS commands and analyzed the records. For C I gave conditional authorization before plan generation instead of reviewing the new binary separately. B2 evidence files initially showed overly broad permissions despite the intended umask. Codex corrected them to owner-only access. In 2-1 I tested a model change with a greeting, promoted it and timed recovery. In 2-2 the longer prompt made an output limit failure visible. Automation helped track versions and hashes, but the acceptance rule and release decision required human judgment.

### Final observations and questions

A healthy HTTP response can hide truncation, and a natural stop can still hide incorrect instructions. I would pair latency and stop reasons with a rubric for factual accuracy and task coverage. How many warm samples per prompt type would support a useful latency comparison? How should a release gate handle a fluent answer that recommends an invalid rollback operation?

## Cleanup

**Status and evidence.** AWS cleanup was carried out on **2026-12-13 in Peru (2026-12-14 UTC)**, after completing the experiments and before the planned final GitHub submission. Before deletion, I downloaded the redacted local evidence archive (`lecture07_closure_redacted_20261213.zip`) and its SHA-256 manifest outside Codespaces and verified the checksum. The original experiment evidence had previously passed its integrity inventory. The saved external archive remains separate from the Git submission.

**Terraform-managed infrastructure.** I reviewed the saved destroy plan `day7-final-cleanup.tfplan` and checked its JSON resource actions: **37 managed resources, all `delete`, with no additions or updates**. The plan covered the lab's API Gateway, Lambda and `live` alias, CloudFront distribution and Origin Access Control, Cognito, IAM, CloudWatch Logs, frontend S3 and related resources. I explicitly executed the reviewed plan; CloudFront deletion took about **3 minutes 3 seconds**. Terraform reported:

```text
Plan: 0 to add, 0 to change, 37 to destroy.
Apply complete! Resources: 0 added, 0 changed, 37 destroyed.
```

A subsequent `terraform -chdir=simplechat/terraform state list` returned no entries.

**Remote state S3.** After checking the empty Terraform state, I ran the course-provided `simplechat/scripts/delete-state-bucket.sh` and manually confirmed the intended lab bucket. It removed all recorded object versions and deletion markers before deleting the versioned state bucket:

```text
State contains no managed resources.
Versions: Deleted 50 items.
DeleteMarkers: Deleted 34 items.
Deleted bucket [redacted].
```

**External Gemini secret.** `aws secretsmanager describe-secret` first confirmed the `simplechat/gemini-api-key` secret existed and had no pending deletion. I then invoked the course-documented `delete-secret --force-delete-without-recovery` command. AWS returned a deletion timestamp of **2026-12-14T00:23:34.177+00:00**; the irreversible deletion request was accepted, although underlying permanent removal can complete asynchronously. Neither the secret value nor its ARN is reproduced here.

**Residual-resource checks.** Read-only AWS CLI queries returned empty arrays (`[]`) for the lab Lambda function, REST API, S3 buckets with the lab prefix and CloudWatch log group. A CloudFront filtered query returned `null`, not `[]`, so that result alone is **not** treated as definitive proof of absence; Terraform did report that the distribution was destroyed successfully. Cognito and IAM deletions were confirmed by the Terraform apply log, but not separately queried in these residual checks. These observations do not establish that the entire AWS account contains no unrelated resources or that billing has already finalized.

**Final submission.** This file now records the observed cleanup rather than a planned date. The remaining administrative action is to review the final Git diff, commit and push the `lec07` branch once, and open a pull request from `lec07` to `main` **within my own fork**. Those GitHub operations are not claimed as completed in this document.
