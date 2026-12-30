# Static website on AWS

This Terraform module hosts a static website at your domain: a private S3 bucket behind CloudFront, with HTTPS, DNS, `www` redirects, and a dashboard that counts visits without cookies or scripts.

## Host a website

<!-- x-release-please-start-version -->
```hcl
module "website" {
  source = "git::https://github.com/7ws/terraform-aws-website.git?ref=v2.0.0"

  name   = "example-website"
  domain = "example.com"
}
```
<!-- x-release-please-end -->

See the other [inputs](#inputs), e.g. [`records`](variables.tf) for the email of the domain.

The first `terraform apply` waits 10 minutes for the certificate, which AWS only issues once the domain uses the `nameservers` output. Turn DNSSEC off at the registrar, set the nameservers, and apply again if it gave up.

## Receive a contact form by email

Set `contact_email` to your address, and use the `contact_form_url` output as the `action` of a form with the fields `name`, `company` and `email`. To ask for something else, set `contact_fields`, e.g. to `["name", "whatsapp"]`.

Every field is required, so mark them as such in the form. To refuse nonsense, e.g. in a phone number, set `contact_patterns`. Replies go to the visitor's `email`, if there is one.

[Turnstile](https://developers.cloudflare.com/turnstile/) keeps bots off the form. Set `cloudflare_account_id`, and `CLOUDFLARE_API_TOKEN` in the environment to a token that can edit Turnstile sites. Then [add the widget to the form](https://developers.cloudflare.com/turnstile/get-started/client-side-rendering/) with the `contact_form_sitekey` output. If you set `content_security_policy`, [allow Turnstile in it](https://developers.cloudflare.com/turnstile/reference/content-security-policy/).

Until AWS [takes the account out of the SES sandbox](https://docs.aws.amazon.com/ses/latest/dg/request-production-access.html), the recipient has to be a verified address or domain.

## Publish pages

Upload them to the `bucket` output, then invalidate the `distribution_id` output:

```sh
aws s3 sync public "s3://$bucket" --delete --cache-control "public, max-age=300"
aws cloudfront create-invalidation --distribution-id "$distribution_id" --paths "/*"
```

- `/` and `/about/` show the `index.html` in that directory, and `/about` redirects to `/about/`.
- `/404.html` is shown for pages that do not exist.

<!-- BEGIN_TF_DOCS -->
## Inputs

| Name | Description | Type | Default |
| --- | --- | --- | --- |
| `domain` | Domain of the website, e.g. `example.com`. `www` redirects to it. | `string` | **Required** |
| `name` | Prefix for the names of every resource, e.g. `example-website`. | `string` | **Required** |
| `bucket` | Name of the bucket that holds the pages. Defaults to `name`. | `string` | `null` |
| `cloudflare_account_id` | Cloudflare account of the Turnstile widget that keeps bots off the contact form. Required to have a contact form. | `string` | `null` |
| `contact_email` | Set it to have a contact form, whose submissions this address receives, e.g. `info@example.com`. | `string` | `null` |
| `contact_fields` | Fields of the contact form to email. Submissions that lack any are refused, and other fields are ignored. Replies go to the visitor's `email`, if it is one of them. | `list(string)` | `["name", "company", "email"]` |
| `contact_patterns` | Regular expressions that fields of the contact form have to match entirely, e.g. `{ whatsapp = "[0-9]{11}" }`. | `map(string)` | `{}` |
| `content_security_policy` | Value of the `Content-Security-Policy` header. Not sent by default. | `string` | `null` |
| `price_class` | Where CloudFront serves the website from: `PriceClass_100`, `PriceClass_200` or `PriceClass_All`. | `string` | `"PriceClass_All"` |
| `records` | Further DNS records of the domain, e.g. for email. The subdomain is `name`, or else the key. Set `full_name` for the domain itself. | `map(object)` | `{}` |
| `subject_alternative_names` | Other domains the certificate covers. They have to include `www`, which is the default. | `list(string)` | `null` |

## Outputs

| Name | Description |
| --- | --- |
| `bucket` | Bucket to upload the pages to. |
| `contact_form_sitekey` | Turnstile site key for the contact form, if any. |
| `contact_form_url` | Address for the `action` of the contact form, if any. |
| `distribution_domain_name` | Address CloudFront gives the website, e.g. `d111111abcdef8.cloudfront.net`. |
| `distribution_id` | CloudFront distribution to invalidate after uploading the pages. |
| `nameservers` | Nameservers to set at the registrar of the domain. |
| `visit_stats_url` | Dashboard with the visits to the website. |
| `zone_id` | ID of the Route 53 zone of the domain. |
<!-- END_TF_DOCS -->
