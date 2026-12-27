#!/bin/sh
# callers.sh PROJ OUT addr...  decompile all callers of addr
cd "$(dirname "$0")/.."; P=$1; O=$2; shift 2
/opt/homebrew/Cellar/ghidra/*/libexec/support/analyzeHeadless $PWD/work/ghidra $P -process -noanalysis -readOnly -scriptPath $PWD/tools/ghidra -postScript Callers.java $O "$@" 2>&1 | grep -E "ERROR|<-" ; wc -l $O
