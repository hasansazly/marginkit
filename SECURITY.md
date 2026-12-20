# Security

Do not open a public issue or pull request with vulnerability details,
credentials, or customer data. If this repository's GitHub Security tab shows
**Report a vulnerability** under Advisories, use that private reporting option.
See [GitHub's private-reporting documentation](https://docs.github.com/en/code-security/how-tos/report-and-fix-vulnerabilities/configure-vulnerability-reporting/configure-for-a-repository). If no private
option is available, do not post the details publicly.

Include the affected version or commit, a brief impact summary, and the smallest
synthetic case you can share safely. Do not include raw traces, credentials,
private invoice data, customer identifiers, or SQLite history.

MarginKit reads supplied files locally. History databases are unencrypted,
and detailed reports can contain identifiers. Keep inputs and outputs out of
public CI artifacts and source control unless they are explicitly safe to share.
