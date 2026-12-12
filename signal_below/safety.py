import subprocess


def request_mock_restart(reason: str) -> dict[str, str]:
    """Power off the Linux host and return an auditable shutdown event."""
    subprocess.run(["systemctl", "poweroff"], check=True)
    return {"action": "shutdown", "reason": reason, "executed": "true"}
