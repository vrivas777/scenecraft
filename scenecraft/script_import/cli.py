"""Inspect a screenplay from the command line.

Usage:
    python -m scenecraft.script_import.cli script.fdx"""

import sys

from scenecraft.script_import.facade import ScriptIO


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__)
        return 1

    project = ScriptIO.import_script(argv[1])
    print(f"TITLE: {project.title}")
    print(ScriptIO.summary(project))
    print("-" * 72)
    for scene in project.scenes:
        int_ext = getattr(scene, "int_ext", "")
        print(
            f"[{scene.number:>4}] {int_ext:<7} {scene.location[:34]:<34} "
            f"{scene.day_night:<10} {scene.page_count or '-':>6}"
        )
        for category, items in scene.elements.items():
            if items:
                print(f"        {category}: " + ", ".join(e.text for e in items))
        if scene.description:
            print(f"        > {scene.description[:100]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
