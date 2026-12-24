"""The wizard reports a bad file or pattern and stays open to fix it."""
from unittest.mock import patch

from textual.widgets import Input

from kube_orb import config as cfg_mod
from kube_orb.models import Deployment
from kube_orb.wizard.app import WizardApp


async def test_bad_files_and_patterns(tmp_path, monkeypatch):
    monkeypatch.setattr(cfg_mod, "CONFIG_DIR", tmp_path)
    monkeypatch.setattr(cfg_mod, "STRINGS_FILE", tmp_path / "strings.yaml")
    monkeypatch.setattr(cfg_mod, "NAMESPACES_DIR", tmp_path / "namespaces")
    broken = "filters: [a\nhighlights: : b"
    (tmp_path / "strings.yaml").write_text(broken)
    saved = tmp_path / "namespaces" / "proj" / "mine.yaml"
    saved.parent.mkdir(parents=True)
    saved.write_text(broken)

    with patch("kube_orb.kubectl.get_namespaces", return_value=["proj"]), \
         patch("kube_orb.kubectl.get_deployments",
               return_value=[Deployment(name="svc", namespace="proj", pod_count=1, selector={})]):
        app = WizardApp(initial_namespace="proj")
        async with app.run_test(size=(120, 50)) as pilot:
            await pilot.pause()
            await pilot.pause()

            def said(text):
                return any(text in n.message for n in app._notifications)

            assert said("strings.yaml")
            app.screen._apply_saved_config("proj", "mine")
            await pilot.pause()
            assert said("mine.yaml")

            screen = app.screen
            screen.query_one("#filter-input", Input).value = "/[/"
            screen._launch()
            await pilot.pause()
            assert app.screen is screen and said("Invalid regex /[/")

            screen.query_one("#filter-input", Input).value = "fine"
            screen._launch()
            await pilot.pause()
            assert app.screen is screen and said("Patterns not saved")
    assert (tmp_path / "strings.yaml").read_text() == broken
