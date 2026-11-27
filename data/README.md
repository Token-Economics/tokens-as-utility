# Snapshot

Pulled from OpenRouter's public API by `experiments/snapshot.py`.

| File | Contents |
| --- | --- |
| `snapshot_meta.json` | UTC timestamp, counts, blend weights |
| `models.json` | Raw `GET /api/v1/models` |
| `endpoints.json` | Raw `GET /api/v1/models/{id}/endpoints` for each fetched model |
| `endpoints.csv` | Compact per-endpoint list prices (dollars per million tokens) |
| `model_spreads.json` | Per-model min/max/spread used in the paper |

Re-pull:

```bash
python3 experiments/snapshot.py
python3 experiments/analyze.py
```
