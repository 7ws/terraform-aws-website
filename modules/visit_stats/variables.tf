variable "name" {
  description = "Name of the dashboard, and prefix of the log resources."
  type        = string
}

variable "distribution_arn" {
  description = "ARN of the CloudFront distribution to count visits of."
  type        = string
}
