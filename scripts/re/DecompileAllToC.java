// Ghidra headless post-script to export named functions as C pseudocode
// @category Analysis

import java.io.*;
import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.FunctionIterator;

public class DecompileAllToC extends GhidraScript {
    @Override
    public void run() throws Exception {
        String outPath = System.getenv("GW040NS_DECOMPILED_DIR");
        File outDir = new File(outPath != null && !outPath.isEmpty() ? outPath : "extracted/decompiled");
        if (!outDir.exists()) outDir.mkdirs();

        String baseName = currentProgram.getName().replace(".", "_");
        File outFile = new File(outDir, baseName + ".c");

        DecompInterface ifc = new DecompInterface();
        ifc.openProgram(currentProgram);

        int count = 0;
        try (PrintWriter pw = new PrintWriter(new FileWriter(outFile))) {
            pw.println("// Decompiled by Ghidra from: " + currentProgram.getName());
            pw.println();
            FunctionIterator it = currentProgram.getFunctionManager().getFunctions(true);
            while (it.hasNext() && !monitor.isCancelled()) {
                Function func = it.next();
                String fname = func.getName();
                if (fname.startsWith("FUN_") || fname.startsWith("thunk_")) continue;
                DecompileResults res = ifc.decompileFunction(func, 30, monitor);
                if (res != null && res.decompileCompleted()) {
                    pw.println("// === " + fname + " @ " + func.getEntryPoint() + " ===");
                    pw.println(res.getDecompiledFunction().getC());
                    pw.println();
                    count++;
                }
            }
        } finally {
            ifc.dispose();
        }
        println("[+] Exported " + count + " named functions to " + outFile.getAbsolutePath());
    }
}
