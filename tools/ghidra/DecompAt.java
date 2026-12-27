// args: outfile, depth, addresses (hex): disassemble, make functions, decompile, follow direct and constant calls to that depth (memory dump imported raw, no analysis)
import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.*;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.*;
import ghidra.program.model.pcode.*;
import java.io.PrintWriter;
import java.util.*;
public class DecompAt extends GhidraScript {
    public void run() throws Exception {
        String[] a = getScriptArgs(); PrintWriter out = new PrintWriter(a[0], "UTF-8"); int depth = Integer.parseInt(a[1]);
        DecompInterface d = new DecompInterface(); d.openProgram(currentProgram);
        List<Address> now = new ArrayList<>(); Set<Address> done = new HashSet<>();
        for (int i = 2; i < a.length; i++) now.add(toAddr(Long.parseLong(a[i], 16)));
        for (int k = 0; k <= depth; k++) {
            List<Address> next = new ArrayList<>();
            for (Address x : now) {
                if (!done.add(x)) continue;
                disassemble(x); Function f = getFunctionAt(x); if (f == null) f = createFunction(x, null);
                if (f == null) { out.println("// no function " + x); continue; }
                DecompileResults r = d.decompileFunction(f, 60, monitor);
                out.println("// ==== " + x); out.println(r.decompileCompleted() ? r.getDecompiledFunction().getC() : "// failed");
                if (r.getHighFunction() == null) continue;
                Iterator<PcodeOpAST> it = r.getHighFunction().getPcodeOps();
                while (it.hasNext()) { PcodeOp p = it.next(); if (p.getOpcode() == PcodeOp.CALL) next.add(p.getInput(0).getAddress()); }
            }
            now = next;
        }
        out.close();
    }
}
