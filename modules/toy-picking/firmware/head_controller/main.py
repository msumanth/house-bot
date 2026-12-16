# Entry point on the Pico: USB CDC serial <-> HeadController, 200 Hz loop.
import select
import sys
import time

import hbproto as P
from board import PicoHW
from head_logic import HeadController

hw = PicoHW()
ctl = HeadController(hw, time.ticks_ms())
dec = P.Decoder()
poll = select.poll()
poll.register(sys.stdin, select.POLLIN)
out = sys.stdout.buffer
inp = sys.stdin.buffer

while True:
    now = time.ticks_ms()
    while poll.poll(0):
        b = inp.read(1)
        if not b:
            break
        for seq, cmd, payload in dec.feed(b):
            out.write(ctl.handle(seq, cmd, payload, now))
    ctl.tick(now)
    time.sleep_ms(5)
