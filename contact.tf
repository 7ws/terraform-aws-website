module "email" {
  source  = "cloudposse/ses/aws"
  version = "0.25.3"
  count   = var.contact_email == null ? 0 : 1

  domain            = var.domain
  zone_id           = module.dns.id
  verify_domain     = true
  verify_dkim       = true
  ses_group_enabled = false
  ses_user_enabled  = false
}

module "contact_form" {
  source  = "terraform-aws-modules/lambda/aws"
  version = "8.13.4"
  count   = var.contact_email == null ? 0 : 1

  function_name = "${var.name}-contact"
  description   = "Emails submissions of the contact form"
  handler       = "handler.handle"
  runtime       = "python3.14"
  architectures = ["arm64"]
  timeout       = 10
  source_path   = "${path.module}/contact_form/handler.py"

  trigger_on_package_timestamp = false

  reserved_concurrent_executions = 2

  environment_variables = {
    DOMAIN    = var.domain
    FIELDS    = join(",", var.contact_fields)
    SENDER    = "website@${var.domain}"
    RECIPIENT = var.contact_email
  }

  attach_policy_statements = true
  policy_statements = {
    email = {
      actions   = ["ses:SendEmail"]
      resources = [module.email[0].ses_domain_identity_arn]
    }
  }

  logging_log_format                = "JSON"
  logging_application_log_level     = "INFO"
  cloudwatch_logs_retention_in_days = 30

  create_lambda_function_url = true
  authorization_type         = "NONE"
  cors = {
    allow_methods = ["POST"]
    allow_origins = ["https://${var.domain}"]
  }

  create_current_version_allowed_triggers = false
  allowed_triggers = {
    PublicUrl = {
      principal              = "*"
      action                 = "lambda:InvokeFunctionUrl"
      function_url_auth_type = "NONE"
    }
    PublicInvoke = {
      principal                = "*"
      action                   = "lambda:InvokeFunction"
      invoked_via_function_url = true
    }
  }
}
