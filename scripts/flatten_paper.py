r"""Flattens a modular LaTeX paper into a single submission-ready .tex file.

AAAI Press requires all sections to be embedded in a single .tex file upon final
submission (AnonymousSubmission / CameraReady guidelines forbid \input for sections).
This script resolves \input{...} statements recursively while preserving comments,
verbatim blocks, and document structure.
"""

from pathlib import Path
import re
import sys


def flatten_latex(file_path: Path, base_dir: Path) -> str:
    content = file_path.read_text(encoding="utf-8")

    def replace_input(match: re.Match) -> str:
        input_target = match.group(1).strip()
        name = input_target if input_target.endswith(".tex") else f"{input_target}.tex"
        # Like the main LaTeX build, resolve nested inputs from paper/ first.
        target_path = base_dir / name
        if not target_path.is_file():
            target_path = file_path.parent / name
        if not target_path.is_file():
            raise FileNotFoundError(f"{file_path.name} includes missing file {name}")

        print(f"Embedding: {target_path}")
        inner_content = flatten_latex(target_path, base_dir).rstrip("\n")
        return f"% --- BEGIN INLINED {input_target} ---\n{inner_content}\n% --- END INLINED {input_target} ---"

    # A figure can have an indented input inside its float.
    pattern = re.compile(r"^[ \t]*\\input\{([^}]+)\}", re.MULTILINE)
    return pattern.sub(replace_input, content)


def main() -> None:
    paper_dir = Path(__file__).resolve().parent.parent / "paper"
    main_tex = paper_dir / "main.tex"
    output_tex = paper_dir / "submission_single.tex"

    if not main_tex.exists():
        print(f"Error: {main_tex} does not exist.")
        sys.exit(1)

    print(f"Flattening {main_tex} -> {output_tex}...")
    flattened = flatten_latex(main_tex, paper_dir)
    output_tex.write_text(flattened, encoding="utf-8")
    print(f"Successfully generated {output_tex} ({len(flattened.splitlines())} lines).")


if __name__ == "__main__":
    main()
