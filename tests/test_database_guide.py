"""Base SQLite + génération du guide GPS (Markdown et JSON)."""
from omnipilot.database import Repository
from omnipilot.guide import build_guide
from omnipilot.models import Step


def make_repo(tmp_path):
    return Repository(tmp_path / "test.db")


def test_run_steps_guide_roundtrip(tmp_path):
    repo = make_repo(tmp_path)
    run_id = repo.create_run("saucedemo_demo", "https://www.saucedemo.com")
    repo.add_step(run_id, Step(action="goto", label="la page de connexion",
                               breadcrumb="Connexion", url="https://www.saucedemo.com/"))
    repo.add_step(run_id, Step(action="click", label="le bouton « Checkout »",
                               breadcrumb="Panier > Checkout",
                               url="https://www.saucedemo.com/cart.html",
                               selector="#checkout"))
    repo.finish_run(run_id, "blocked", "Finish bloqué sans confirmation.")

    run = repo.get_run(run_id)
    assert run["status"] == "blocked"
    steps = repo.list_steps(run_id)
    assert [s.action for s in steps] == ["goto", "click"]

    markdown, payload = build_guide("Démo", "https://www.saucedemo.com", steps)
    guide_id = repo.save_guide(run_id, "Démo", markdown, payload)

    assert repo.list_guides()[0]["id"] == guide_id
    guide = repo.get_guide(guide_id)
    assert "Panier > Checkout" in guide["markdown"]
    assert "Venoth RAJASEKARAN" in guide["markdown"]
    assert guide["payload"]["steps"][1]["selector"] == "#checkout"
    assert repo.get_guide(9999) is None
    assert repo.get_run(9999) is None


def test_schema_idempotent(tmp_path):
    path = tmp_path / "test.db"
    Repository(path).close()
    repo = Repository(path)  # réouverture sans erreur
    assert repo.list_runs() == []
    repo.close()


def test_guide_markdown_structure():
    steps = [
        Step(action="goto", label="la page", breadcrumb="Connexion"),
        Step(action="blocked", label="le bouton « Finish »",
             breadcrumb="Checkout > Finish", detail="Bloqué."),
    ]
    markdown, payload = build_guide("Titre", "https://x.example", steps)
    assert markdown.startswith("# 🧭 Guide GPS — Titre")
    assert "1. **Ouvrez** la page" in markdown
    assert "Action critique bloquée" in markdown
    assert payload["path_summary"] == "Connexion > Checkout > Finish"
