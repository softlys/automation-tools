# Telegram update replay lab

Reproduce duplicate deliveries and webhook failures without a bot token or live chats. Use a disposable SQLite queue to replay synthetic Telegram updates against a bot running on your own computer.

## Five-minute failure drill

Python 3.10+ and the standard library. Run from the repository root in two terminals. Use a fresh queue for each exercise.

Terminal 1:

```sh
python demo.py
```

Terminal 2:

```sh
python relay.py --db drill.sqlite --load sample.json --port 8765
```

Wait at least two seconds and run:

```sh
python relay.py --db drill.sqlite --port 8765
python relay.py --db drill.sqlite
python -m unittest
```

| Update | First round | Second round |
|---|---|---|
| 101 (twice) | 503, one pending job | 204, sent |
| 104 | 204, sent | skipped |
| 105 | 422, dead | skipped |

Stop the demo with Ctrl+C. To test your own local handler, use its port. It must accept JSON POST requests at /webhook. Run only one worker per database. Use an isolated test handler with outgoing actions disabled.

## Design

[relay.py](relay.py) validates a JSON array, then inserts the batch in one transaction. Duplicate IDs with identical payloads are ignored. Conflicting payloads roll back the batch. Use separate databases per bot. Updates are dispatched in ID order among due jobs and include an Idempotency-Key header.

A 2xx response marks the row sent. Network failures, 408, 429 and 5xx schedule another attempt after 2, 4 and 8 seconds respectively across successive retries. Each invocation sends at most one round. The fourth failure or a permanent response moves the job to dead. After fixing the receiver use `python relay.py --db drill.sqlite --retry-dead` to requeue failed jobs.

Delivery is **at least once** under retries. A crash after the receiver accepts a request but before local commit can cause redelivery. The receiver must deduplicate side effects. This is a local testing utility, not a public webhook endpoint. Payloads are stored in plaintext. Keep personal data out of fixtures and remove local test databases after use.

[test_relay.py](test_relay.py) runs a loopback HTTP server, reopens SQLite between rounds and tests rollback and retry exhaustion.

## Inspect without sending

Run `python report.py sample.json` and open report.html. The offline report reads only update IDs. It sorts unique IDs, counts extra deliveries and lists absent ranges. Gaps alone do not prove data loss.

![Offline update audit](preview.png)
