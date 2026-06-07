from __future__ import annotations

import os

from redis import Redis
from rq import Queue, Worker


def main() -> None:
    redis_url = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
    connection = Redis.from_url(redis_url)
    worker = Worker([Queue("default", connection=connection)], connection=connection)
    worker.work()


if __name__ == "__main__":
    main()

