#!/bin/sh
# Decompile from a Ghidra project: dec.sh PROJ OUT addr|in:ADDR|ref:ADDR ...
cd "$(dirname "$0")/.."; P=$1; O=$2; shift 2
/opt/homebrew/Cellar/ghidra/*/libexec/support/analyzeHeadless ${GP:-work/ghidra} $P -process -noanalysis -readOnly -scriptPath $PWD/tools/ghidra -postScript DecompTable.java $O "$@" 2>&1 | grep -E "ERROR|not in a function|no function" ; wc -l $O
