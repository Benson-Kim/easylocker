# Device simulator vectors

Made with the Python device simulator, seed `1`. Do not edit them by hand. A test in `apps/device-sim` fails when they are not what the simulator makes today. Then make them again, from the root of the repository:

```
PYTHONPATH=apps/device-sim:packages/rules/python .venv/bin/python -m device_sim record apps/field/fixtures
```

- `*.jsonl`: one scenario each. `request_signature` in a `batch` line signs the whole request, see "Signing requests" in [the README](../README.md).
- `seeds.json`: the private seeds of the devices in those scenarios, read from the simulator's objects (`signing_seed`, `mac_seed` for the verifier key, `platform_seed`), and the typed codes (`entries`). They come from a public seed and protect nothing.

The bytes of the format itself are fixed by `packages/rules/vectors/signed_event/`, not here.
