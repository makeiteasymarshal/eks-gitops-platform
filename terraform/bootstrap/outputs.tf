output "state_bucket" {
  value = aws_s3_bucket.tfstate.bucket
}

output "lock_table" {
  value = aws_dynamodb_table.tflock.name
}

output "github_variables" {
  description = "Copy these into GitHub -> Settings -> Secrets and variables -> Actions -> Variables."
  value = {
    AWS_REGION            = var.region
    AWS_ECR_ROLE_ARN      = aws_iam_role.ecr_push.arn
    AWS_TF_PLAN_ROLE_ARN  = aws_iam_role.terraform_plan.arn
    AWS_TF_APPLY_ROLE_ARN = aws_iam_role.terraform_apply.arn
    TF_STATE_BUCKET       = aws_s3_bucket.tfstate.bucket
    ECR_REGISTRY          = "${local.account_id}.dkr.ecr.${var.region}.amazonaws.com"
  }
}
