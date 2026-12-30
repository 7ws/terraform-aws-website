variable "name" {
  description = "Prefix for the names of every resource, e.g. `example-website`."
  type        = string
}

variable "domain" {
  description = "Domain of the website, e.g. `example.com`. `www` redirects to it."
  type        = string
}

variable "bucket" {
  description = "Name of the bucket that holds the pages. Defaults to `name`."
  type        = string
  default     = null
}

variable "subject_alternative_names" {
  description = "Other domains the certificate covers. They have to include `www`, which is the default."
  type        = list(string)
  default     = null
}

variable "records" {
  description = "Further DNS records of the domain, e.g. for email. The subdomain is `name`, or else the key. Set `full_name` for the domain itself."
  type = map(object({
    name      = optional(string)
    full_name = optional(string)
    type      = string
    ttl       = number
    records   = list(string)
  }))
  default = {}
}

variable "contact_email" {
  description = "Set it to have a contact form, whose submissions this address receives, e.g. `info@example.com`."
  type        = string
  default     = null
}

variable "contact_fields" {
  description = "Fields of the contact form to email. Submissions that lack any are refused, and other fields are ignored. Replies go to the visitor's `email`, if it is one of them."
  type        = list(string)
  default     = ["name", "company", "email"]
}

variable "contact_patterns" {
  description = "Regular expressions that fields of the contact form have to match entirely, e.g. `{ whatsapp = \"[0-9]{11}\" }`."
  type        = map(string)
  default     = {}
}

variable "cloudflare_account_id" {
  description = "Cloudflare account of the Turnstile widget that keeps bots off the contact form. Required to have a contact form."
  type        = string
  default     = null

  validation {
    condition     = var.contact_email == null || var.cloudflare_account_id != null
    error_message = "A contact form requires cloudflare_account_id."
  }
}

variable "content_security_policy" {
  description = "Value of the `Content-Security-Policy` header. Not sent by default."
  type        = string
  default     = null
}

variable "price_class" {
  description = "Where CloudFront serves the website from: `PriceClass_100`, `PriceClass_200` or `PriceClass_All`."
  type        = string
  default     = "PriceClass_All"
}
