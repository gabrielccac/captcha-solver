import contextlib
import json
import os
import sys

driver = None
try:
    with open(os.devnull, 'w') as sink, contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink):
        from seleniumbase import sb_cdp
        with open(os.path.join(os.path.dirname(__file__), 'chrome-args.json'), encoding='utf-8') as handle:
            browser_args = json.load(handle)
        driver = sb_cdp.Chrome(headless=False, browser_args=browser_args)
    print(json.dumps({'endpoint': driver.get_endpoint_url()}), flush=True)
    sys.stdin.readline()
except Exception:
    sys.exit(1)
finally:
    if driver is not None:
        with open(os.devnull, 'w') as sink, contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink), contextlib.suppress(Exception):
            driver.quit()
