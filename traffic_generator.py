import itertools
import time

import requests


URLS = [
    "http://target-app:5000/",
    "http://target-app:5000/health",
    "http://target-app:5000/slow",
    "http://target-app:5000/unstable",
]


def main():
    for url in itertools.cycle(URLS):
        try:
            response = requests.get(url, timeout=5)
            print(f"traffic | {url} | status={response.status_code}", flush=True)
        except requests.RequestException as exc:
            print(f"traffic | {url} | error={exc}", flush=True)
        time.sleep(2)


if __name__ == "__main__":
    main()
