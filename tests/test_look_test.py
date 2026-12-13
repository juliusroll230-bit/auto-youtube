"""Test neuer Look (Julius 13.12.2026): 13. bis 16.12. 10 Shorts am Tag, alle Blockwelt, danach wieder die Config."""
import datetime as dt
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["DATA_DIR"] = tempfile.mkdtemp(prefix="testlook-test-")

import store  # noqa: E402

cfg = dict(store.DEFAULT_CONFIG)
mid, after = dt.datetime(2026, 12, 14, 10), dt.datetime(2026, 12, 17, 10)
assert len(store.hours_for(cfg, mid)) == 10 and store.shorts_cap(cfg, mid) == 10 and store.block_share(cfg, mid) == 1.0
assert len(store.hours_for(cfg, after)) == 5 and store.shorts_cap(cfg, after) == 5
print("ok")
