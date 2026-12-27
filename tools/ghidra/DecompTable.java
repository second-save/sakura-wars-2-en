// Decompile functions: args = outfile, then either "table:ADDR:COUNT" or plain hex addresses.
import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.*;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import java.io.PrintWriter;
import java.util.*;

public class DecompTable extends GhidraScript {
    public void run() throws Exception {
        String[] a = getScriptArgs();
        PrintWriter out = new PrintWriter(a[0], "UTF-8");
        DecompInterface d = new DecompInterface();
        d.openProgram(currentProgram);
        LinkedHashMap<Long, String> todo = new LinkedHashMap<>();
        for (int i = 1; i < a.length; i++) {
            if (a[i].startsWith("table:")) {
                String[] p = a[i].split(":");
                long base = Long.parseLong(p[1], 16);
                int n = Integer.parseInt(p[2]);
                for (int k = 0; k < n; k++) {
                    long t = getInt(toAddr(base + 4L * k)) & 0xffffffffL;
                    todo.put(t, todo.getOrDefault(t, "") + String.format(" op%02x", k));
                }
            } else if (a[i].startsWith("ref:")) {   // functions that read the literal-pool word at ADDR
                for (ghidra.program.model.symbol.Reference r : getReferencesTo(toAddr(Long.parseLong(a[i].substring(4), 16)))) {
                    Function f = getFunctionContaining(r.getFromAddress());
                    if (f != null) todo.put(f.getEntryPoint().getOffset(), " refs " + a[i] + " from " + r.getFromAddress());
                    else println("ref from " + r.getFromAddress() + " not in a function");
                }
            } else if (a[i].startsWith("in:")) {
                Function f = getFunctionContaining(toAddr(Long.parseLong(a[i].substring(3), 16)));
                if (f != null) todo.put(f.getEntryPoint().getOffset(), " contains " + a[i]);
                else {                          // SH-4: go back to the first push of a prologue (mov.l rN,@-r15)
                    long t = Long.parseLong(a[i].substring(3), 16) & ~1L, lo = t - 0x4000;
                    while (t > lo && !((getShort(toAddr(t)) & 0xf00f) == 0x2006 && (getShort(toAddr(t)) & 0xf00) == 0xf00 && (getShort(toAddr(t - 2)) & 0xff0f) != 0x2f06)) t -= 2;
                    if (t > lo) todo.put(t, " guessed start of " + a[i]); else println("no function contains " + a[i]);
                }
            } else todo.put(Long.parseLong(a[i], 16), "");
        }
        for (Map.Entry<Long, String> e : todo.entrySet()) {
            Address ad = toAddr(e.getKey());
            Function f = getFunctionAt(ad);
            if (f == null) { disassemble(ad); f = createFunction(ad, null); }
            out.println("// ==== " + ad + e.getValue());
            if (f == null) { out.println("// no function"); continue; }
            DecompileResults r = d.decompileFunction(f, 60, monitor);
            out.println(r.decompileCompleted() ? r.getDecompiledFunction().getC() : "// failed " + r.getErrorMessage());
        }
        out.close();
    }
}
