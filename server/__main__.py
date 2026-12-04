#!/usr/bin/env python

import os
import signal
import sys

from waitress import serve

from . import app


def main():
    # systemd stops the service with SIGTERM, which kills Python without running the atexit hooks (LEDs off, turntable
    # closed): a turntable bridge left open makes the next start fail its first I2C transaction.
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    port = os.environ.get('FLASK_RUN_PORT', 5000)
    print(f'Starting server on port {port}')
    serve(app, listen=f'*:{port}')


if __name__ == '__main__':
    main()
