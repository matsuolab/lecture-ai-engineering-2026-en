#!/usr/bin/env bash
# ------------------------------------------------------------
# Terraform の state を保存した S3 バケットを削除する（演習の最後の片付け）。
#
# 使い方（リポジトリのルートで実行）:
#   ./scripts/delete-state-bucket.sh
#
# - 先に terraform destroy を済ませておくこと。
#   state に管理中のリソースが残っている場合は、削除せずに終了する。
# - バケット内のすべての版（バージョン）を削除するため、元に戻せない。
# ------------------------------------------------------------
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TF_DIR="${SCRIPT_DIR}/../terraform"

REGION="${AWS_REGION:-us-east-1}"
ACCOUNT_ID="$(aws sts get-caller-identity --query Account --output text)"
BUCKET="${STATE_BUCKET:-simplechat-tfstate-${ACCOUNT_ID}-${REGION}}"

echo "AWS account : ${ACCOUNT_ID}"
echo "State bucket : ${BUCKET}"
echo

if ! aws s3api head-bucket --bucket "${BUCKET}" --expected-bucket-owner "${ACCOUNT_ID}" >/dev/null 2>&1; then
  echo "The bucket was not found. There is nothing to remove."
  exit 0
fi

# state に管理中のリソースが残っていないか確認する
if [ -z "${SKIP_STATE_CHECK:-}" ]; then
  REMAINING="$(terraform -chdir="${TF_DIR}" state list 2>/dev/null || echo "__ERROR__")"
  if [ "${REMAINING}" = "__ERROR__" ]; then
    echo "Could not run terraform state list."
    echo "Run terraform init -backend-config=backend.hcl in the terraform directory and try again."
    exit 1
  fi
  if [ -n "${REMAINING}" ]; then
    echo "State still contains resources. Run terraform destroy first:"
    echo "${REMAINING}"
    exit 1
  fi
  echo "State contains no managed resources."
fi

read -r -p "Enter the bucket name to delete it: " ANSWER
if [ "${ANSWER}" != "${BUCKET}" ]; then
  echo "Cancelled because the name did not match."
  exit 1
fi

# すべての版と削除マーカーを消してから、バケットを削除する
for KIND in Versions DeleteMarkers; do
  while :; do
    COUNT="$(aws s3api list-object-versions --bucket "${BUCKET}" --max-items 500 \
      --query "length(${KIND} || \`[]\`)" --output text)"
    [ "${COUNT}" = "0" ] && break
    aws s3api delete-objects --bucket "${BUCKET}" --delete "$(aws s3api list-object-versions \
      --bucket "${BUCKET}" --max-items 500 \
      --query "{Objects: ${KIND}[].{Key: Key, VersionId: VersionId}, Quiet: \`true\`}" --output json)" >/dev/null
    echo "${KIND}: Deleted ${COUNT} items."
  done
done

aws s3api delete-bucket --bucket "${BUCKET}" --region "${REGION}"
rm -f "${TF_DIR}/backend.hcl"
echo "Deleted bucket ${BUCKET}."
