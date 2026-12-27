// args: outfile, then addresses: decompile every caller of each (plus literal-pool users)
import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.*;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.symbol.Reference;
import java.io.PrintWriter;
import java.util.*;
public class Callers extends GhidraScript {
    void add(Set<Function> s, Address a, int depth) {
        for (Reference r : getReferencesTo(a)) {
            Function f = getFunctionContaining(r.getFromAddress());
            if (f != null) { if (s.add(f)) println(a + " <- " + f.getEntryPoint()); }
            else if (depth > 0) { println(a + " <- data " + r.getFromAddress()); add(s, r.getFromAddress(), depth - 1); }
        }
    }
    public void run() throws Exception {
        String[] a = getScriptArgs();
        PrintWriter out = new PrintWriter(a[0], "UTF-8");
        DecompInterface d = new DecompInterface(); d.openProgram(currentProgram);
        Set<Function> s = new LinkedHashSet<>();
        for (int i = 1; i < a.length; i++) add(s, toAddr(Long.parseLong(a[i], 16)), 2);
        for (Function f : s) {
            out.println("// ==== " + f.getEntryPoint());
            DecompileResults r = d.decompileFunction(f, 60, monitor);
            out.println(r.decompileCompleted() ? r.getDecompiledFunction().getC() : "// failed");
        }
        out.close();
    }
}
