variable "name" {
  type = string
}

variable "vpc_id" {
  type = string
}

variable "subnet_ids" {
  description = "Private (database) subnet IDs."
  type        = list(string)
}

variable "allowed_security_group_ids" {
  description = "Security groups allowed to reach port 5432 (EKS node / cluster SGs)."
  type        = list(string)
}

variable "db_name" {
  type    = string
  default = "orders"
}

variable "username" {
  type    = string
  default = "orders_app"
}

variable "instance_class" {
  type    = string
  default = "db.t4g.micro"
}

variable "multi_az" {
  type    = bool
  default = false
}

variable "deletion_protection" {
  type    = bool
  default = false
}

variable "secret_name" {
  description = "Secrets Manager name used by External Secrets Operator."
  type        = string
}

variable "tags" {
  type    = map(string)
  default = {}
}
