"""Publish the web demo to a free Hugging Face Space.

Needs HF_TOKEN (write access) and the key of the model provider in .env.
  .venv/bin/python deploy_space.py
"""
import os
import shutil
import tempfile
from pathlib import Path

from huggingface_hub import HfApi

from venue_desk.crew import load_env, PROVIDERS

load_env()
api = HfApi(token=os.environ["HF_TOKEN"])
user = api.whoami()["name"]
repo = f"{user}/venue-desk"
api.create_repo(repo, repo_type="space", space_sdk="gradio", exist_ok=True)

with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    for item in ["app.py", "venue_desk", "data", "requirements.txt"]:
        src = Path(item)
        (shutil.copytree if src.is_dir() else shutil.copy)(src, d / item)
    shutil.rmtree(d / "venue_desk" / "__pycache__", ignore_errors=True)
    (d / "README.md").write_text(
        "---\ntitle: Venue Desk\nemoji: 📅\ncolorFrom: indigo\ncolorTo: green\nsdk: gradio\nsdk_version: 6.33.0\npython_version: \"3.12\"\n"
        "app_file: app.py\npinned: false\nshort_description: CrewAI agents for events venue enquiries\n---\n\n"
        "Code: https://github.com/MrunalKulkarni082/venue-desk-crewai\n")
    api.upload_folder(folder_path=str(d), repo_id=repo, repo_type="space")

# keys go in as Space secrets, never into the files
for _, key, _ in PROVIDERS.values():
    if key and os.getenv(key):
        api.add_space_secret(repo, key, os.environ[key])
if os.getenv("LLM_PROVIDER"):
    api.add_space_variable(repo, "LLM_PROVIDER", os.environ["LLM_PROVIDER"])
api.add_space_variable(repo, "HOST", "0.0.0.0")
print(f"https://huggingface.co/spaces/{repo}")
