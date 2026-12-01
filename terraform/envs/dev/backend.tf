# Partial backend config - bucket is passed at init time so the account ID is
# never hard-coded:
#   terraform init -backend-config="bucket=<TF_STATE_BUCKET>"
terraform {
  backend "s3" {
    key            = "envs/dev/terraform.tfstate"
    region         = "ap-south-1"
    dynamodb_table = "eks-gitops-tflock"
    encrypt        = true
  }
}
