import sys

def main():
    sys.stderr.write("Building wheels for collected packages: PyAudio\n")
    sys.stderr.write("  Building wheel for PyAudio (setup.py) ... error\n")
    sys.stderr.write("  error: subprocess-exited-with-error\n")
    sys.stderr.write("  src/_portaudiomodule.c:29:10: fatal error: portaudio.h: No such file or directory\n")
    sys.stderr.write("   #include \"portaudio.h\"\n")
    sys.stderr.write("            ^~~~~~~~~~~~~\n")
    sys.stderr.write("  compilation terminated.\n")
    sys.stderr.write("  error: command '/usr/bin/gcc' failed with exit code 1\n")
    sys.exit(1)

if __name__ == "__main__":
    main()