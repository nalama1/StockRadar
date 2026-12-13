# AWS Service Guidelines

## Project Context

Stock Radar is a static web dashboard for a supermarket manager (synthetic data only).
Architecture: CSV -> Python script (runs locally, batch) -> data.json -> AWS Amplify Hosting.
There is NO backend at runtime. The MVP must stay minimal, static, and cheap.

## Approved Services (MVP)

The project SHALL use only the following AWS services unless explicitly approved:

- AWS Amplify Hosting (static site, serves the `web/` folder)
- Amazon Bedrock (optional, batch use only, see Bedrock section)
- AWS IAM (least privilege)
- AWS Budgets (cost alert)

## Approved for Future Work (documented in README, NOT built in the MVP)

- Amazon S3, AWS Glue Crawler and Amazon Athena (data layer)
- Amazon Cognito (authentication)
- Amazon QuickSight (advanced analytics)
- AWS Cost Explorer (cost chart, queried offline by script)

## Services Not Allowed

- AWS Lambda, Amazon API Gateway, Amazon DynamoDB (no runtime backend in the MVP)
- Amazon EC2, Amazon RDS, Amazon ECS / EKS
- Amazon OpenSearch, Amazon SageMaker
- AWS Glue ETL jobs (Spark)
- Self-managed databases or servers

Reason: The project must remain static, serverless, cost-efficient, and deliverable within a weekend.

## Architecture Rules

- No login, no API, no database in the MVP. Authentication is documented as future work.
- `generate_data.py` runs locally as a batch process and writes `web/data.json`.
- The web page only reads `data.json` and renders it in the browser.
- Do not rewrite working code. Make the smallest change that solves the problem.

## Data Rules

- All data is synthetic test data. Never include real people, customers, or companies.
- Three CSV sources (`products.csv`, `sales.csv`, `inventory.csv`) are joined by `product_id`.
- Metrics are always calculated by code, never by an AI model.
- State clearly in the README that the data is synthetic.

## Cost Optimization

- Target total cost under ~$2 per month.
- Prefer pay-per-use pricing and avoid idle resources.
- Create an AWS Budget of $20 with an email alert.
- Avoid unnecessary AI model invocations.
- Minimize the amount of data and the prompt size sent to Amazon Bedrock.

## AWS Amplify Hosting

- Deploy the `web/` folder as a static site with no build step.
- Use an `amplify.yml` with `baseDirectory: web`.
- Connect the GitHub repository (main branch) for continuous deployment.
- After regenerating `data.json`, commit and push so the site updates.

## Amazon Bedrock

- Optional. Used only through `python generate_data.py --bedrock`, run locally, one call per product.
- Use a small model (Amazon Nova Micro) in us-east-1. Verify the model ID in the console.
- The model only phrases the recommendation. All numbers come from the code.
- Send only the minimum facts needed (status, coverage days, days without sales, YoY change, tied-up capital, suggested purchase).
- Validate or fall back to the rule-based recommendation if the call fails.
- Never include personal or sensitive information in prompts.
- Never call Bedrock from the browser.

## Security

- Never commit credentials, keys, or secrets. Keep a `.gitignore`.
- Use least-privilege IAM, scoped only to what is needed (for example, `bedrock:InvokeModel` for the chosen model).
- Fail securely and show clear error messages in the UI.

## Monitoring

- Amplify Hosting provides build and access logs. No custom monitoring is needed for the MVP.
- Logs and the repository SHALL NOT contain credentials, secrets, or personal data.

## Infrastructure

- The MVP is deployed through the Amplify console connected to GitHub.
- Infrastructure as code (CloudFormation) is optional and out of scope for the MVP.
- If it is added later, store templates in the `/infra` directory.

## Code and Language Conventions

- Code, comments, and variable names are in English.
- The user interface text is in Spanish.
- The README is two files: README.md in English and README.es.md in Spanish, each linking to the other.

## Future Scalability

- Document, do not build: S3 + Glue Crawler + Athena as the data layer, Cognito for authentication, QuickSight for analytics, and real data (Corporación Favorita on Kaggle).
- Avoid unnecessary complexity during the MVP.