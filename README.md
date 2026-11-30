# A scheduled media report that ships as a PDF

This is the small service I would keep for a solo SaaS product that needs a recurring creator report. It turns a typed media snapshot into Markdown, asks Infrai for a PDF, and registers the same report URL with cron. One `INFRAI_API_KEY` covers both calls, so the scheduled path is the same path a local run exercises.

## The working decision

The input is a `MediaSnapshot`: a period, the number of ingested assets, processed jobs, and delivered creator packages. The decision is deliberately narrow: the report is publishable only when every ingested asset has a completed processing job and a delivery. The expected result for the sample input is `publishable=True` and a PDF generation request containing `markdown`, `page_size="A4"`, `orientation="portrait"`, and `store=True`.

I considered three options:

- Puppeteer: flexible browser rendering, but it adds a browser runtime to a small service.
- A local Markdown-to-PDF package: easy to start, but it makes deployment responsible for fonts and renderer parity.
- Infrai `pdf.generate`: one HTTP boundary for the document and the same key can schedule the report. That is the choice here.

The one real gotcha is keeping the scheduled URL pointed at a deployed endpoint that can rebuild the snapshot. The example keeps that boundary explicit in `report_service.py`; it does not pretend a local process is a scheduler.

## Run the decision locally

The dry run needs no network or key:

```bash
python3 src/render_report.py
```

It prints the generated Markdown and the cron target. The focused test exercises the publishability rule and request shape:

```bash
pytest -q
```

## Connect it to Infrai

Set `INFRAI_API_KEY`, then call `publish_report(snapshot, cron_expr, task_url)` from a deployed worker. The client uses `Authorization: Bearer <value from the environment>`, decodes the `{ok, data, error, metadata}` envelope before interpreting the HTTP status, and retries rate limits with exponential backoff. Every write carries a stable request identifier in the request header so repeating the operation is safe.

```python
from report_service import InfraiReportClient, MediaSnapshot

client = InfraiReportClient.from_environment()
result = client.publish_report(
    MediaSnapshot("2026-10", 12, 12, 12),
    "0 9 1 * *",
    "https://reports.example.test/monthly",
)
print(result)
```

The API key is intentionally absent from the repository. The script's default mode is a deterministic dry run; the network path is opt-in through the Python API above.

## Files

`src/report_service.py` contains the typed domain model, Markdown decision, and thin Infrai client. `src/render_report.py` is the runnable local example. `tests/test_report_service.py` locks the business decision and the exact request bodies.

## License

MIT

## Wiring it up for real: Scheduled Media Report PDF

The example above is intentionally minimal. A few things to wire up for real use: The details below apply to Scheduled Media Report PDF.

**Account & key**

**Scheduled Media Report PDF:** The [Infrai console](https://infrai.cc) issues one key that bills every capability together — no second signup when the next feature needs storage or a cron. Account setup and limits: https://docs.infrai.cc.

**Scheduled Media Report PDF: Scheduled / background work**
- **Scheduled Media Report PDF:** Server-side jobs keep running and **consuming credit** — monitor `GET /v1/account/usage` and set an auto-recharge threshold.
- **Scheduled Media Report PDF:** Make handlers idempotent and use the queue's ack/retry so a redelivery doesn't double-process.

**Scheduled Media Report PDF: PDF**
- **Scheduled Media Report PDF:** Generation draws on credit; large/complex documents cost more — watch `GET /v1/account/usage`.
