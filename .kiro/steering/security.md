# Security Guidelines

Applies to Stock Radar: a static dashboard (local Python batch script -> data.json -> AWS Amplify Hosting) with synthetic data only. There is no login, API, or database in the MVP.

## Secrets Management

Never commit or expose:

- AWS Access Keys, Secret Access Keys, and Session Tokens
- AWS account IDs in documentation (use <AWS_ACCOUNT_ID>)
- .env files and any file with credentials
- API keys and tokens
- Private keys (.pem, .key, .p12) and SSH keys
- GitHub Personal Access Tokens
- Any secret inside generate_data.py, index.html, or data.json

Rules:

- The browser never receives credentials. The web page only reads static files.
- Use AWS credentials only on the local machine that runs `python generate_data.py --bedrock`, through the AWS CLI profile or environment variables.
- If a secret is committed by mistake: rotate it immediately in AWS IAM, then remove it from the repository. Deleting the file in a new commit is not enough.

## Sensitive Data

- All data is synthetic test data.
- Never commit or use real people, customers, employees, or real company data.
- Never download real datasets into the repository (for example, Corporación Favorita from Kaggle). Link to the source in the README instead.
- Never include personal data in Amazon Bedrock prompts. Prompts contain only product metrics.

## AWS Resources

- Serve the site only over HTTPS (AWS Amplify Hosting provides it by default).
- The only public resource is the Amplify Hosting URL, and it contains only synthetic data.
- Follow the Principle of Least Privilege:
  - For Bedrock, allow only `bedrock:InvokeModel` on the chosen model.
  - Do not use the root account or AdministratorAccess for daily work or for scripts.
  - Prefer an IAM user or role with only the needed permissions, with MFA enabled.
- Keep an AWS Budget of $20 with an email alert.
- Do not create unused resources. Delete anything created for testing when finished.

## Input and Output Safety

- The MVP has no user input beyond two dropdown filters.
- When rendering data in the page, prefer `textContent` over `innerHTML` if the data could ever come from an untrusted source.
- Amazon Bedrock output is only text shown to the manager. All numbers come from the code, never from the model. If the call fails, fall back to the rule-based recommendation.
- Never call Bedrock from the browser.

## Future Work (document in the README, not built in the MVP)

- Authentication with Amazon Cognito.
- If an S3 data layer is added: keep buckets private, enable encryption at rest, and block public access.
- If an API is added: restrict permissions and CORS to the minimum.