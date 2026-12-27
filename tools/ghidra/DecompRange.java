// args: outfile, low, high address (hex): decompile every function in the range
import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.*;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import java.io.PrintWriter;
public class DecompRange extends GhidraScript {
    public void run() throws Exception {
        String[] a = getScriptArgs(); PrintWriter out = new PrintWriter(a[0], "UTF-8");
        DecompInterface d = new DecompInterface(); d.openProgram(currentProgram);
        long lo = Long.parseLong(a[1], 16), hi = Long.parseLong(a[2], 16);
        for (Function f : currentProgram.getFunctionManager().getFunctions(toAddr(lo), true)) {
            if (f.getEntryPoint().getOffset() >= hi) break;
            DecompileResults r = d.decompileFunction(f, 60, monitor);
            out.println("// ==== " + f.getEntryPoint()); out.println(r.decompileCompleted() ? r.getDecompiledFunction().getC() : "// failed");
        }
        out.close();
    }
}
