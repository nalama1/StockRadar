# Security Policy

## Scope

Stock Radar is a static dashboard: a local Python batch script writes `web/data.json`,
which AWS Amplify Hosting serves over HTTPS. There is no backend, no API, no database,
and no login. All data is synthetic.

## Security practices

- **No secrets in the repository.** No AWS keys, tokens, or credentials are committed.
  Credentials stay on the local machine that runs `generate_data.py`.
- **HTTPS only.** The site is served exclusively over HTTPS by AWS Amplify Hosting.
- **Least-privilege IAM.** The only AWS permission used is `bedrock:InvokeModel` on the
  chosen model, and only on the local machine that runs the script with `--bedrock`.
- **Bedrock never called from the browser.** Amazon Bedrock is invoked only by the local
  batch script, never from `index.html`.
- **Synthetic data only.** No real people, customers, or companies appear anywhere in the
  repository or in Bedrock prompts.
- **Output escaping.** The dashboard escapes all values from `data.json` before rendering.

## Reporting a vulnerability

Please do **not** open a public GitHub Issue for security vulnerabilities.
Use GitHub's private advisory feature instead:

**https://github.com/nalama1/stockRadar/security/advisories/new**

Describe the vulnerability, its potential impact, and steps to reproduce it.
This is a solo-maintained project; reports will be addressed on a best-effort basis.
