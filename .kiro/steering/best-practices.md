# AWS Best Practices

Applies to Stock Radar: a static dashboard (CSV -> local Python batch -> data.json -> AWS Amplify Hosting) with synthetic data only.

- Prefer serverless and managed services. For the MVP, use only AWS Amplify Hosting (and Amazon Bedrock as an optional local batch step).
- Minimize operational costs: no idle resources, target under ~$2 per month, and keep a $20 AWS Budget alert.
- Encrypt data in transit: serve the site only over HTTPS (Amplify Hosting provides it by default).
- Encrypt data at rest: if S3 is added in future work, enable default encryption and block public access.
- Never expose credentials: no keys or secrets in the repository, the code, `data.json`, or the browser. Keep a `.gitignore` and use local AWS credentials only on the machine that runs the script.
- Use least-privilege IAM (for example, only `bedrock:InvokeModel` for the chosen model).
- Validate data: `generate_data.py` must handle missing or empty values (no division by zero, no null crashes). The UI has no user input in the MVP; if filters or forms are added, validate them.
- Handle errors gracefully: if Bedrock fails, fall back to the rule-based recommendation; if `data.json` fails to load, show a clear message in the UI.
- Log only necessary information. Never log credentials or personal data.
- Use synthetic data only. Never include real people, customers, or companies.
- Follow the AWS Well-Architected Framework in proportion to the MVP. Document in the README how each pillar is addressed (cost optimization and security are the main ones) and what is left as future work.