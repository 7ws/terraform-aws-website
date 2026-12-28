module "certificate" {
  source  = "terraform-aws-modules/acm/aws"
  version = "6.3.1"

  region                    = "us-east-1" # CloudFront only accepts certificates from this region.
  domain_name               = var.domain
  subject_alternative_names = coalesce(var.subject_alternative_names, ["www.${var.domain}"])
  zone_id                   = module.dns.id
  validation_method         = "DNS"
  validation_timeout        = "10m"
}

module "dns" {
  source  = "terraform-aws-modules/route53/aws"
  version = "6.5.1"

  name = var.domain

  records = merge(var.records, {
    for address in setproduct([var.domain, "www.${var.domain}"], ["A", "AAAA"]) :
    join(" ", address) => {
      full_name = address[0]
      type      = address[1]
      alias = {
        name    = module.cdn.cloudfront_distribution_domain_name
        zone_id = module.cdn.cloudfront_distribution_hosted_zone_id
      }
    }
  })
}
