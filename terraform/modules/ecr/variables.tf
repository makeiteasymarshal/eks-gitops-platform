variable "prefix" {
  description = "Repository name prefix, e.g. eks-gitops -> eks-gitops/orders."
  type        = string
}

variable "repositories" {
  description = "List of service names that need an ECR repository."
  type        = list(string)
}

variable "keep_last_images" {
  description = "How many images to keep per repository."
  type        = number
  default     = 30
}

variable "force_delete" {
  description = "Allow terraform destroy to delete repositories that still contain images (handy for a demo)."
  type        = bool
  default     = true
}

variable "tags" {
  type    = map(string)
  default = {}
}
