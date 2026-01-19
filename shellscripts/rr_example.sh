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
# there's UNICORN_LOG_LEVEL="2" if you need to print insns
if [[ $RUNLAST == 1 ]]; then
    rrrr -l -c -t ${PYTHON} -- -x "./scripts/rrgdbscript.sh"
else
    LD_LIBRARY_PATH="/home/alex/software/source/unicorn/build" rrrr -c -t ${PYTHON} -a ./test.py -- -x "./scripts/rrgdbscript.sh"
fi