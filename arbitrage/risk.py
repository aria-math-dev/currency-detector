"""Rules that stop trading before a bad day becomes a disaster.

Real trading firms check every order against rules like these. Here they guard
the pretend account, one Guard per delay.
"""

import os

STOP_FILE = "STOP"   # create a file with this name and no new trade starts


class Guard:
    def __init__(self, max_loss=None, max_in_a_row=None, max_open=None, stop_file=STOP_FILE):
        self.max_loss = max_loss            # dollars the account may be down in total
        self.max_in_a_row = max_in_a_row    # losing trips one after the other
        self.max_open = max_open            # trips under way at the same time
        self.stop_file = stop_file
        self.total = 0.0
        self.losses = 0                     # losing trips since the last good one
        self.halted = None                  # why trading stopped. It stays stopped
        self.refused = 0

    def allows(self, under_way):
        """May a new trip start, with this many already under way?"""
        if self.halted is None and self.stop_file and os.path.exists(self.stop_file):
            self.halted = "somebody pressed stop"
        full = self.max_open is not None and under_way >= self.max_open
        if self.halted or full:
            self.refused += 1
            return False
        return True

    def ended(self, profit):
        self.total += profit
        self.losses = self.losses + 1 if profit < 0 else 0
        if self.halted:
            return
        if self.max_loss is not None and self.total <= -self.max_loss:
            self.halted = f"it lost ${-self.total:.2f}, the limit is ${self.max_loss:g}"
        elif self.max_in_a_row is not None and self.losses >= self.max_in_a_row:
            self.halted = f"{self.losses} losing trades in a row"
