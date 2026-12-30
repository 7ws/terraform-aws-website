output "nameservers" {
  description = "Nameservers to set at the registrar of the domain."
  value       = module.dns.name_servers
}

output "zone_id" {
  description = "ID of the Route 53 zone of the domain."
  value       = module.dns.id
}

output "bucket" {
  description = "Bucket to upload the pages to."
  value       = module.bucket.s3_bucket_id
}

output "distribution_id" {
  description = "CloudFront distribution to invalidate after uploading the pages."
  value       = module.cdn.cloudfront_distribution_id
}

output "distribution_domain_name" {
  description = "Address CloudFront gives the website, e.g. `d111111abcdef8.cloudfront.net`."
  value       = module.cdn.cloudfront_distribution_domain_name
}

output "contact_form_url" {
  description = "Address for the `action` of the contact form, if any."
  value       = one(module.contact_form[*].lambda_function_url)
}

output "contact_form_sitekey" {
  description = "Turnstile site key for the contact form, if any."
  value       = one(cloudflare_turnstile_widget.contact_form[*].sitekey)
}

output "visit_stats_url" {
  description = "Dashboard with the visits to the website."
  value       = "https://console.aws.amazon.com/cloudwatch/home?region=us-east-1#dashboards/dashboard/${var.name}-visits"
}
