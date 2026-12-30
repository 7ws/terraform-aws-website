mock_provider "aws" {
  mock_data "aws_iam_policy_document" {
    defaults = {
      json = "{}"
    }
  }

  mock_resource "aws_cloudfront_function" {
    defaults = {
      arn = "arn:aws:cloudfront::123456789012:function/example-website-redirect-www"
    }
  }

  mock_resource "aws_cloudwatch_log_group" {
    defaults = {
      arn = "arn:aws:logs:us-east-1:123456789012:log-group:example-website-visits"
    }
  }

  mock_resource "aws_cloudwatch_log_delivery_destination" {
    defaults = {
      arn = "arn:aws:logs:us-east-1:123456789012:delivery-destination:example-website-visits"
    }
  }

  mock_resource "aws_cloudfront_distribution" {
    defaults = {
      arn = "arn:aws:cloudfront::123456789012:distribution/EXAMPLE"
    }
  }
}

mock_provider "cloudflare" {}

override_module {
  target = module.certificate
  outputs = {
    acm_certificate_arn = "arn:aws:acm:us-east-1:123456789012:certificate/00000000-0000-0000-0000-000000000000"
  }
}

variables {
  name   = "example-website"
  domain = "example.com"
}

run "email_records_are_kept_next_to_the_website" {
  command = plan

  # Given
  variables {
    records = {
      mail = {
        full_name = "example.com"
        type      = "MX"
        ttl       = 300
        records   = ["1 mail.example.com"]
      }
    }
  }

  # When / Then
  assert {
    condition = toset(keys(module.dns.records)) == toset([
      "mail",
      "example.com A",
      "example.com AAAA",
      "www.example.com A",
      "www.example.com AAAA",
    ])
    error_message = "The domain lacks records of the website, or of its email."
  }
}

run "a_contact_form_emails_submissions_and_keeps_bots_off" {
  command = plan

  # Given / When
  variables {
    contact_email         = "info@example.com"
    cloudflare_account_id = "0123456789abcdef0123456789abcdef"
  }

  # Then
  assert {
    condition     = length(module.contact_form) == 1 && length(module.email) == 1
    error_message = "There is no contact form to email its submissions."
  }

  assert {
    condition     = one(cloudflare_turnstile_widget.contact_form).domains == tolist(["example.com"])
    error_message = "Bots are not kept off the contact form of the website."
  }
}

run "a_contact_form_open_to_bots_is_refused" {
  command = plan

  # Given / When
  variables {
    contact_email = "info@example.com"
  }

  # Then
  expect_failures = [var.cloudflare_account_id]
}

run "a_contact_form_may_email_an_address_of_another_domain" {
  command = plan

  # Given / When
  variables {
    contact_email         = "info@example.org"
    cloudflare_account_id = "0123456789abcdef0123456789abcdef"
  }

  # Then
  assert {
    condition     = toset(local.contact_identities) == toset(["example.com", "example.org", "info@example.org"])
    error_message = "The contact form lacks permission to email its recipient."
  }
}

run "pages_are_only_readable_through_the_website" {
  # Given / When
  command = apply

  # Then
  assert {
    condition = (
      data.aws_iam_policy_document.bucket.statement[0].principals == toset([{
        type        = "Service"
        identifiers = toset(["cloudfront.amazonaws.com"])
      }]) &&
      one(data.aws_iam_policy_document.bucket.statement[0].condition).values == tolist([module.cdn.cloudfront_distribution_arn])
    )
    error_message = "Something other than the website can read the pages."
  }
}
