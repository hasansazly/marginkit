# Release contract
1. Accept matched task IDs per customer. Reject malformed records and missing prices.
2. Count each unique charge once per task. Keep retries and failures in spend.
3. Recognize revenue once per successful task. Compare customer margins independently.
4. Fail CI on low quality, low margin or excessive cost per success growth.
5. Preserve integer arithmetic through decisions. Reproduce results offline.
6. Benchmark against independent accounting totals. Require identical workloads and published versions for competitive claims.
