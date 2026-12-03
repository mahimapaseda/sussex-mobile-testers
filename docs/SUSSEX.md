# Sussex College web runs

Public site under test: `https://www.sussexcollege.lk`

## One-time secrets

```powershell
# Already set: ARTIFACT_PASSPHRASE + results_public.pem
# Required for agents (paste your key when prompted):
gh secret set ANTHROPIC_API_KEY
# or: gh secret set LLM_API_KEY   # with -f llm_base_url=... for compatible providers
```

## Web-only GitHub Actions run

```bash
gh workflow run agent-testers.yml \
  -f web_url=https://www.sussexcollege.lk \
  -f web_personas=tom,amelie,lena,arjun \
  -f android_personas=none \
  -f ios_personas=none \
  -f brief=briefs/sussex-web.md

gh run watch
bash scripts/collect.sh <run-id>
```

## Local overflow audit (no LLM)

```bash
python scripts/sussex_web_audit.py
# writes runs/local-sussex-web/SUMMARY.md + screenshots
```
