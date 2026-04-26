import sys

def main():
    sys.stderr.write("Traceback (most recent call last):\n")
    sys.stderr.write("  File \"train_model.py\", line 4, in <module>\n")
    sys.stderr.write("    import bitsandbytes as bnb\n")
    sys.stderr.write("OSError: libcusparse.so.11: cannot open shared object file: No such file or directory\n")
    sys.exit(1)

if __name__ == "__main__":
    main()