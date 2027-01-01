"""Starts Ovation, or checks a build with --self-test."""

import sys


def main() -> int:
    if "--self-test" in sys.argv[1:]:
        from ovation import self_test

        return self_test.run()
    from ovation.window import run

    run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
