"""Atomic replacement tolerant of brief Windows reader/antivirus handles."""

import os
import time


def replace_file(source, destination):
    for attempt in range(8):
        try:
            os.replace(source, destination)
            return
        except PermissionError:
            if attempt == 7:
                raise
            time.sleep(0.01 * (attempt + 1))
