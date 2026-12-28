module "bucket" {
  source  = "terraform-aws-modules/s3-bucket/aws"
  version = "5.18.0"

  bucket        = coalesce(var.bucket, var.name)
  attach_policy = true
  policy        = data.aws_iam_policy_document.bucket.json
}

data "aws_iam_policy_document" "bucket" {
  statement {
    actions = [
      "s3:GetObject",
      "s3:ListBucket", # Without it, S3 answers 403 rather than 404 for missing pages.
    ]
    resources = [
      module.bucket.s3_bucket_arn,
      "${module.bucket.s3_bucket_arn}/*",
    ]

    principals {
      type        = "Service"
      identifiers = ["cloudfront.amazonaws.com"]
    }

    condition {
      test     = "StringEquals"
      variable = "AWS:SourceArn"
      values   = [module.cdn.cloudfront_distribution_arn]
    }
  }
}

module "cdn" {
  source  = "terraform-aws-modules/cloudfront/aws"
  version = "6.8.0"

  aliases             = [var.domain, "www.${var.domain}"]
  comment             = var.domain
  default_root_object = "index.html"
  http_version        = "http2and3"
  price_class         = var.price_class

  origin = {
    bucket = {
      domain_name               = module.bucket.s3_bucket_bucket_regional_domain_name
      origin_access_control_key = "bucket"
    }
  }

  origin_access_control = {
    bucket = {
      name             = var.name
      origin_type      = "s3"
      signing_behavior = "always"
      signing_protocol = "sigv4"
    }
  }

  default_cache_behavior = {
    target_origin_id            = "bucket"
    viewer_protocol_policy      = "redirect-to-https"
    cache_policy_name           = "Managed-CachingOptimized"
    response_headers_policy_key = "security"
    function_association = {
      viewer-request = {
        function_key = "redirect_www"
      }
    }
  }

  custom_error_response = [
    {
      error_code         = 404
      response_code      = 404
      response_page_path = "/404.html"
    },
  ]

  cloudfront_functions = {
    redirect_www = {
      name    = "${var.name}-redirect-www"
      comment = "Redirects to ${var.domain}, and finds the index page of directories"
      publish = true
      code    = templatefile("${path.module}/viewer-request.js", { domain = var.domain })
    }
  }

  response_headers_policies = {
    security = {
      name = var.name
      security_headers_config = {
        content_security_policy = var.content_security_policy == null ? null : {
          content_security_policy = var.content_security_policy
          override                = true
        }
        content_type_options = {
          override = true
        }
        referrer_policy = {
          referrer_policy = "strict-origin-when-cross-origin"
          override        = true
        }
        strict_transport_security = {
          access_control_max_age_sec = 31536000
          override                   = true
        }
      }
    }
  }

  viewer_certificate = {
    acm_certificate_arn = module.certificate.acm_certificate_arn
    ssl_support_method  = "sni-only"
  }
}
