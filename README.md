# Error Explainer CLI

A pip-installable CLI that turns a stack trace or error log into a plain-English
root cause and a concrete fix. Works on any language's traceback format — it's
just text in, structured answer out.

## Installing

```bash
pip install -e .
export ANTHROPIC_API_KEY=sk-ant-...
```

## Using it

```bash
explain-error app.log            # from a file
cat app.log | explain-error      # from stdin
explain-error app.log --json     # machine-readable output
```