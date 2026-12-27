# Verify a real SAM.gov API key

The [public opportunities API](https://open.gsa.gov/api/get-opportunities-public-api/) requires the account holder's API key. SAM.gov's [terms](https://sam.gov/about/terms-of-use) prohibit sharing an individual account key with other people. Never post the key in chat, an issue, a commit or a log.

## Local check (preferred for keeping the key under your own control)

Clone this repository and, from its root, enter the key in your own shell without displaying it (Bash):

    read -rs SAM_API_KEY
    export SAM_API_KEY
    python3 -m samgov.check_connection
    unset SAM_API_KEY

Paste the key at the silent prompt and press Enter. The check makes just one public API request, asks for one notice, and confirms that a returned record can be parsed. It prints a record count, not the key, the request URL or notice text. It is not a full live-integration test.

## Optional GitHub Actions check

Only use this option if you are comfortable with GitHub's hosted runner processing the key, control who can modify this repository and its workflows, and are permitted to use your key that way. Other people with write or admin access could alter workflows to access secrets. If in doubt, use the local check instead.

1. In your repository, open **Settings → Secrets and variables → Actions → New repository secret**.
2. Set the name to `SAM_API_KEY` and the value to your personal key, then save. Never use the Variables tab.
3. On the Actions tab, choose **SAM.gov connection check**, select main and click **Run workflow**.
4. The workflow runs the offline tests, then makes one bounded API call. Check its result. It does not write notice data or credentials to the repository, log raw responses, or upload artifacts.

This is deliberately manual. It does not start recurring collection or publish results. Once the live API check works, choose a narrow acquisition scope, confirm quotas, and use the existing local refresh and report commands before deciding how to schedule collection.
