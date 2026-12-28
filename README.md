# Static website on AWS

This Terraform module hosts a static website at your domain: a private S3 bucket behind CloudFront, with HTTPS, DNS, `www` redirects, and a dashboard that counts visits without cookies or scripts.

## Host a website

```hcl
module "website" {
  source = "git::https://github.com/7ws/terraform-aws-website.git?ref=v1.0.0"

  name   = "example-website"
  domain = "example.com"
}
```

See the other inputs in [variables.tf](variables.tf), e.g. `records` for the email of the domain.

The first `terraform apply` waits 10 minutes for the certificate, which AWS only issues once the domain uses the `nameservers` output. Turn DNSSEC off at the registrar, set the nameservers, and apply again if it gave up.

## Publish pages

Upload them to the `bucket` output, then invalidate the `distribution_id` output:

```sh
aws s3 sync public "s3://$bucket" --delete --cache-control "public, max-age=300"
aws cloudfront create-invalidation --distribution-id "$distribution_id" --paths "/*"
```

- `/` and `/about/` show the `index.html` in that directory, and `/about` redirects to `/about/`.
- `/404.html` is shown for pages that do not exist.
