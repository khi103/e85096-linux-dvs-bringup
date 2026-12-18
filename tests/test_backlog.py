"""The camera owner may stop enqueueing, but every returned pair must be consumed."""
from pathlib import Path
import sys
import threading
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tools/runtime')]
import pipeline


class Backlog(unittest.TestCase):
    payload=bytes(pipeline.decoder.DMA)

    def test_display_only(self):
        q=pipeline.Analysis(None,threading.Event(),physical=True)
        for i in range(32):
            n=sum(q.display(j*30000) for j in range(1,9))
            self.assertEqual(n,8 if i<4 else 4 if i<8 else 2 if i<16 else 1)
            self.assertFalse(q.stopping())
            q.submit(self.payload,i,False)
        self.assertTrue(q.paused and q.stopping() and q.stop.is_set())

    def test_all_submitted_frames(self):
        # Hold the worker on entry so scheduling cannot affect the thresholds.
        entered,release,stop=threading.Event(),threading.Event(),threading.Event()
        seen=[]
        def process(data,tag,drain):
            entered.set()
            self.assertTrue(release.wait(2))
            self.assertIs(data,self.payload)
            seen.append((tag,drain))
        with pipeline.Analysis(process,stop,physical=True) as q:
            q.submit(self.payload,0,False)
            self.assertTrue(entered.wait(1))
            try:
                for i in range(1,33):
                    self.assertFalse(q.stopping())
                    q.submit(self.payload,i,False)
                self.assertTrue(q.paused and q.stopping())
                for i in range(33,33+pipeline.capture.COUNT):
                    q.submit(self.payload,i,True)
                self.assertEqual(q.peak,40)
                self.assertFalse(q.pressure)
            finally:
                release.set()
        self.assertEqual(seen,[(i,i>=33) for i in range(41)])
        self.assertEqual(q.count,41)

    def test_hard_limit_still_fails(self):
        q=pipeline.Analysis(None,threading.Event(),physical=True)
        for i in range(64):
            q.submit(self.payload,i,False)
            self.assertEqual(q.pressure,i>=55)
        with self.assertRaisesRegex(RuntimeError,'queue full'):
            q.submit(self.payload,64,True)

    def test_error_beats_pause(self):
        q=pipeline.Analysis(None,threading.Event(),physical=True)
        for i in range(32):
            q.submit(self.payload,i,False)
        q.error=RuntimeError('bad packet')
        with self.assertRaisesRegex(RuntimeError,'bad packet'):
            q.stopping()


if __name__=='__main__':
    unittest.main()
