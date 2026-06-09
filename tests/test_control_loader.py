from app.config import Settings
from app.services.control_loader import ControlLoader


def test_control_loader_reads_sample_libraries() -> None:
    settings = Settings.from_env()
    loader = ControlLoader(settings)
    controls = loader.load_controls()

    assert len(controls) >= 18
    assert loader.get_control("ISO-27001-A.12.4") is not None
    assert loader.get_control("NIST-CSF-DE.AE-03") is not None
