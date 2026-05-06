from monitor import check_once
from remediation import restart_app, stop_app, wait_for_health


def assert_check(name, condition):
    result = "PASS" if condition else "FAIL"
    print(f"{result} | {name}")
    if not condition:
        raise SystemExit(1)


def main():
    assert_check("app starts and becomes healthy", restart_app(reason="smoke_test_start"))
    assert_check("normal health check passes", check_once(remediate=False))
    assert_check(
        "slow endpoint is detected as an incident",
        not check_once(url="http://127.0.0.1:5000/slow", remediate=False),
    )
    assert_check(
        "crash endpoint is detected and remediation runs",
        not check_once(url="http://127.0.0.1:5000/crash", remediate=True),
    )
    assert_check("app is healthy after crash remediation", wait_for_health())

    stop_app()
    assert_check("down app is detected and restarted", not check_once(remediate=True))
    assert_check("app is healthy after down remediation", wait_for_health())

    stop_app()
    print("Smoke test completed successfully.")


if __name__ == "__main__":
    main()
