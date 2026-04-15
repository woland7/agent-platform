# Worker

The worker service runs Dramatiq consumers for platform jobs.

For the initial migration it also starts a lightweight scheduler loop that enqueues Telegram deal scans at the configured interval.
