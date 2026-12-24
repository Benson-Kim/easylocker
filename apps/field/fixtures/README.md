# Device simulator vectors

Made with the Python device simulator at commit `e24d146` of `feat/p32-device-sim`, seed `1`. Do not edit them by hand. If the wire shapes change, make them again and expect the tests to say what moved.

- `*.jsonl`: `python -m device_sim run <name> --seed 1 --out <name>.jsonl`, unchanged.
- `seeds.json`: the private seeds of the devices in those scenarios, read from the simulator's objects (`signing_seed`, `mac_seed` for the verifier key, `platform_seed`), and the typed codes (`entries`). They come from a public seed and protect nothing.

The bytes of the format itself are fixed by `packages/rules/vectors/signed_event/`, not here.
