# Security Policy

## Supported Versions

This project does not maintain multiple versions; only the `main` branch is
supported. Fixes are applied directly to `main` and there are no maintained
release branches or backports.

## Reporting a Vulnerability

If you discover a security vulnerability, please report it privately rather
than opening a public GitHub Issue. You can do so through GitHub's private
security advisory feature:

**https://github.com/nalama1/stockRadar/security/advisories/new**

Alternatively, you can reach the maintainer directly at
**acujilem@espol.edu.ec**.

Please include:

- A description of the vulnerability and its potential impact
- Steps to reproduce it
- Any relevant logs, requests, or screenshots (with personal data redacted)

This is a solo-maintained project, so there's no dedicated security team.
Reports will be reviewed and addressed on a best-effort basis, but please
expect response times consistent with an individually maintained open
source project rather than a formal security program.

## Security Posture

This project is built with the following security practices in mind:

- **Private storage**: Product images are stored in a private Amazon S3
  bucket. Access happens exclusively through presigned URLs, never through
  public bucket access.
- **Authorization on API endpoints**: API Gateway endpoints require AWS IAM
  authorization, using temporary, scoped credentials issued by an Amazon
  Cognito Identity Pool.
- **No hardcoded credentials**: The codebase does not contain AWS access
  keys, secrets, or other credentials. AWS resources use IAM roles, and
  frontend configuration uses environment variables.
- **Encryption**: Data is encrypted at rest (S3, DynamoDB) and in transit
  (HTTPS/TLS for all API and AWS service communication).
- **Least privilege IAM**: Each Lambda function's IAM role is scoped to the
  specific AWS resources and actions it needs.

## Known Limitations (Hackathon / Demo Project)

**Do not store real, sensitive, or personally identifiable data in this
deployment.**
