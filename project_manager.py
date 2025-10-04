# project_manager.py
import os
import json
import zipfile
from typing import Optional

class ProjectManager:
    def __init__(self, base_dir: str = "pythagon_projects"):
        self.base_dir = base_dir
        os.makedirs(self.base_dir, exist_ok=True)

    def save(self, name: str, code: str) -> None:
        path = os.path.join(self.base_dir, f"{name}.pthg")
        with open(path, "w", encoding="utf-8") as f:
            f.write(code)

    def load(self, name: str) -> Optional[str]:
        path = os.path.join(self.base_dir, f"{name}.pthg")
        if not os.path.exists(path):
            return None
        with open(path, "r", encoding="utf-8") as f:
            return f.read()

    def list_projects(self):
        res = []
        for fname in os.listdir(self.base_dir):
            if fname.endswith(".pthg"):
                res.append(fname[:-5])
        return res

    def export_zip(self, name: str, zip_path: str) -> bool:
        proj_file = os.path.join(self.base_dir, f"{name}.pthg")
        if not os.path.exists(proj_file):
            return False
        with zipfile.ZipFile(zip_path, "w") as z:
            z.write(proj_file, arcname=f"{name}.pthg")
        return True

    def import_zip(self, zip_path: str) -> bool:
        try:
            with zipfile.ZipFile(zip_path, "r") as z:
                z.extractall(self.base_dir)
            return True
        except Exception:
            return False
