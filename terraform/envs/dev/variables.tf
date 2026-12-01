variable "region" {
  type    = string
  default = "ap-south-1"
}

variable "project" {
  type    = string
  default = "eks-gitops"
}

variable "environment" {
  type    = string
  default = "dev"
}

variable "vpc_cidr" {
  type    = string
  default = "10.20.0.0/16"
}

variable "cluster_version" {
  type    = string
  default = "1.31"
}

variable "services" {
  description = "Microservices that get an ECR repository."
  type        = list(string)
  default     = ["frontend", "orders", "payments"]
}

variable "admin_principal_arns" {
  description = "Extra IAM users/roles that get cluster-admin via EKS access entries (e.g. your own IAM user)."
  type        = list(string)
  default     = []
}

variable "gitops_repo_url" {
  description = "Git repository ArgoCD watches."
  type        = string
  default     = "https://github.com/makeiteasymarshal/eks-gitops-platform.git"
}

variable "gitops_repo_token" {
  description = "GitHub fine-grained token (read-only Contents) - only needed while the repo is private."
  type        = string
  default     = ""
  sensitive   = true
}

variable "ci_plan_role_arn" {
  description = "IAM role used by GitHub Actions for terraform plan (bootstrap output AWS_TF_PLAN_ROLE_ARN)."
  type        = string
  default     = ""
}
