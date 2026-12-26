import sys
from .check import main as check_main


def main():
    args = sys.argv[1:]
    if args and args[0] == "check":
        args = args[1:]
    return check_main(args)


if __name__ == "__main__":
    sys.exit(main())
