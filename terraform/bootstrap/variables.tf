variable "region" {
  description = "AWS region for the state bucket and IAM resources."
  type        = string
  default     = "ap-south-1"
}

variable "project" {
  description = "Project name used as a prefix for every resource."
  type        = string
  default     = "eks-gitops"
}

variable "github_owner" {
  description = "GitHub user or organisation that owns the repository."
  type        = string
}

variable "github_repo" {
  description = "GitHub repository name."
  type        = string
  default     = "eks-gitops-platform"
}
