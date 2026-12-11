"""Launch the offline encoder experiment from its project-local PyTorch environment."""

import runpy
import sys
from pathlib import Path


def main():
    root = Path(__file__).resolve().parents[2]
    environment = root / "outputs" / "setup" / "torch-cpu"
    if Path(sys.prefix).resolve() != environment.resolve():
        raise RuntimeError("Run this script with outputs/setup/torch-cpu/Scripts/python.exe")
    # Reuse the existing NumPy, ORT and tokenizer installation read-only.
    # The venv's official PyTorch and its dependencies remain first on the path.
    sys.path.extend((str(root), str(root / "src"), str(root / ".venv" / "Lib" / "site-packages")))
    runpy.run_module("research.context_development.counterfactual_deep_training",
                     run_name="__main__")


if __name__ == "__main__":
    main()
