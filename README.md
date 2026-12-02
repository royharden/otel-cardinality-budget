# Offline OpenTelemetry metric cardinality budget

An educational CLI that uses an in-memory OpenTelemetry Python counter to count distinct attribute sets in a synthetic batch. Three observations produce two series. The report contains the metric name, budget, count, and result. It omits attribute values and uses no telemetry exporter. The sample illustrates a cardinality check on a finite batch. Production sizing and backend billing require separate measurements.

## Prepare dependencies

Use x86-64 Linux, Python 3.10 or newer, Git, uv, and the system library `libseccomp.so.2`. Run these provisioning commands from the directory containing `budget.py`. Provisioning needs access to GitHub and PyPI. The study process itself runs with network operations denied.

```sh
git clone --no-checkout https://github.com/open-telemetry/opentelemetry-python.git ../opentelemetry-python-reference
pin=9ffd585e2f5eb296e2c9e834887b382af0c18727
git -C ../opentelemetry-python-reference archive --format=zip --output="$PWD/.pinned.zip" "$pin" \
  opentelemetry-api/src opentelemetry-sdk/src opentelemetry-semantic-conventions/src LICENSE \
  opentelemetry-api/pyproject.toml opentelemetry-sdk/pyproject.toml opentelemetry-semantic-conventions/pyproject.toml
uv --no-config --no-cache pip install --no-deps --target .deps --no-compile-bytecode \
  'https://files.pythonhosted.org/packages/18/67/36e9267722cc04a6b9f15c7f3441c2363321a3ea07da7ae0c0707beb2a9c/typing_extensions-4.15.0-py3-none-any.whl#sha256=f0fa19c6845758ab08074a0cfa8b7aecb71c999ca73d62883bc25cc018c4e548'
sha256sum .pinned.zip .deps/typing_extensions.py
```

The launcher expects archive SHA-256 `e200df4dc6982b88a6e25015be9c4e11adc768b4e279affaf451cca3b5cee063` and module SHA-256 `433d11d170d3a24d2eb065ebc1bfe848cea7e3d7ce68567ab52bea2d4c2f7ed8`. If archive bytes differ, check the Git archive implementation and exact paths before proceeding. The launcher fails on a digest mismatch.

## Run offline

```sh
python3 -B run.py probe.py
python3 -B run.py test_budget.py
python3 -B run.py budget.py 2
python3 -B run.py budget.py 1
```

Budget 2 returns `{"budget":2,"metric":"requests","series":2,"status":"ok"}` and exits 0. Budget 1 returns `{"budget":1,"metric":"requests","series":2,"status":"over_budget"}` and exits 1. Missing or invalid budgets exit 2. The launcher uses a disposable process environment, verifies network denial before importing the SDK, and requires the supported Linux guard.

## Provenance and terms

This is the original OSI-39-OTEL study. It uses source from the exact [OpenTelemetry Python reference commit](https://github.com/open-telemetry/opentelemetry-python/tree/9ffd585e2f5eb296e2c9e834887b382af0c18727) (API and SDK `1.44.0.dev`, semantic conventions `0.65b0.dev`). The launcher imports the archived source directly. Keep the [Apache-2.0 license](https://github.com/open-telemetry/opentelemetry-python/blob/9ffd585e2f5eb296e2c9e834887b382af0c18727/LICENSE) in the local archive and the PSF-2.0 license bundled with [typing_extensions 4.15.0](https://pypi.org/project/typing-extensions/4.15.0/) in its local distribution metadata. Dependency bytes are provisioned separately. The original study is published under GitHub's public repository terms with no additional license grant.