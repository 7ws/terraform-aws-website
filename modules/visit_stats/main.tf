locals {
  region = "us-east-1" # CloudFront only delivers logs through this region.
}

resource "aws_cloudwatch_log_group" "visits" {
  region = local.region

  name              = "/aws/vendedlogs/cloudfront/${var.name}"
  retention_in_days = 90
}

resource "aws_cloudwatch_log_delivery_source" "distribution" {
  region = local.region

  name         = var.name
  log_type     = "ACCESS_LOGS"
  resource_arn = var.distribution_arn
}

resource "aws_cloudwatch_log_delivery_destination" "log_group" {
  region = local.region

  name          = var.name
  output_format = "json"

  delivery_destination_configuration {
    destination_resource_arn = aws_cloudwatch_log_group.visits.arn
  }
}

resource "aws_cloudwatch_log_delivery" "visits" {
  region = local.region

  delivery_source_name     = aws_cloudwatch_log_delivery_source.distribution.name
  delivery_destination_arn = aws_cloudwatch_log_delivery_destination.log_group.arn

  record_fields = [
    "date",
    "time",
    "c-ip",
    "c-country",
    "cs-method",
    "cs-uri-stem",
    "sc-status",
    "cs(Referer)",
    "cs(User-Agent)",
  ]
}

resource "aws_cloudwatch_dashboard" "visits" {
  dashboard_name = var.name

  dashboard_body = jsonencode({
    start          = "-P30D"
    periodOverride = "inherit"
    widgets = [
      for index, widget in [
        {
          title = "Page views and unique visitors per day"
          view  = "timeSeries"
          stats = "stats count(*) as views, count_distinct(`c-ip`) as visitors by bin(1d)"
        },
        {
          title = "Top pages"
          view  = "table"
          stats = "stats count(*) as views, count_distinct(`c-ip`) as visitors by `cs-uri-stem` as page | sort views desc"
        },
        {
          title = "Top referrers"
          view  = "table"
          stats = "stats count(*) as views by `cs(Referer)` as referrer | sort views desc"
        },
        {
          title = "Top countries"
          view  = "table"
          stats = "stats count_distinct(`c-ip`) as visitors by `c-country` as country | sort visitors desc"
        },
        ] : {
        type   = "log"
        x      = index % 2 * 12
        y      = floor(index / 2) * 8
        width  = 12
        height = 8
        properties = {
          title  = widget.title
          view   = widget.view
          region = local.region
          query = join(" | ", [
            "SOURCE '${aws_cloudwatch_log_group.visits.name}'",
            "filter `cs-method` = 'GET' and `cs-uri-stem` like /(\\/|\\.html)$/ and `sc-status` like /^(200|304)$/",
            "filter `cs(User-Agent)` not like /(?i)(bot|crawl|spider|slurp|curl|python|monitor)/",
            widget.stats,
          ])
        }
      }
    ]
  })
}
