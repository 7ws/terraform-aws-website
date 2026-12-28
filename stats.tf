module "visit_stats" {
  source = "./modules/visit_stats"

  name             = "${var.name}-visits"
  distribution_arn = module.cdn.cloudfront_distribution_arn
}
