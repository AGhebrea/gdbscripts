# cooked python: /home/alex/software/source/cpython/install/bin/python3.13
PYTHON=/usr/bin/python3.13
# PYTHON=/home/alex/software/source/cpython/install/bin/python3.13
VENV=.venv
RUNLAST=0
if [ -v VENV ]; then
    source .venv/bin/activate
    PYTHON=.venv/bin/python3.13
fi
OPTIND=1
while getopts ":l" opt; do
    case "$opt" in
        l) RUNLAST=1 ;;
    esac
done

LD_LIBRARY_PATH="/home/alex/software/source/unicorn/build" gdb -x "./scripts/rrgdbscript.sh" ${PYTHON} ./test.py 