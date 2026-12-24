from device_sim import SERVICE_NAME


def test_package_is_importable() -> None:
    assert SERVICE_NAME == "device-sim"
