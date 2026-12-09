import subprocess
import sys
import time

STEPS = [
    ("extract", "src.extract"),
    ("load", "src.load"),
    ("quality", "src.check_quality"),
]


def main() -> int:
    for name, module in STEPS:
        print(f"\n=== {name} ===")
        start = time.perf_counter()
        result = subprocess.run([sys.executable, "-m", module])
        print(f"--- {name}: exit={result.returncode}, {time.perf_counter() - start:.1f}s")
        if result.returncode != 0:
            print(f"Dừng pipeline tại bước '{name}'.")
            return result.returncode
    print("\nPipeline hoàn tất.")
    return 0


if __name__ == "__main__":
    sys.exit(main())