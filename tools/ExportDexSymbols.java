import com.android.tools.smali.dexlib2.Opcodes;
import com.android.tools.smali.dexlib2.dexbacked.DexBackedDexFile;
import com.android.tools.smali.dexlib2.iface.ClassDef;
import com.android.tools.smali.dexlib2.iface.Method;
import com.android.tools.smali.dexlib2.iface.instruction.ReferenceInstruction;
import com.android.tools.smali.dexlib2.iface.reference.FieldReference;
import com.android.tools.smali.dexlib2.iface.reference.MethodReference;

import java.io.BufferedWriter;
import java.io.IOException;
import java.io.OutputStreamWriter;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.HexFormat;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.zip.GZIPOutputStream;
import java.util.zip.ZipFile;

/** Export DEX structural facts useful for matching hooks and adapting patches. */
public final class ExportDexSymbols {
    private static BufferedWriter gzip(Path path) throws IOException {
        return new BufferedWriter(new OutputStreamWriter(new GZIPOutputStream(Files.newOutputStream(path)), StandardCharsets.UTF_8));
    }
    private static String escape(Object value) {
        return value == null ? "" : value.toString().replace("\\", "\\\\").replace("\t", "\\t")
                .replace("\r", "\\r").replace("\n", "\\n");
    }
    private static void row(BufferedWriter out, Object... values) throws IOException {
        for (int i = 0; i < values.length; i++) {
            if (i > 0) out.write('\t');
            out.write(escape(values[i]));
        }
        out.newLine();
    }
    private static String prototype(MethodReference method) {
        return "(" + String.join("", method.getParameterTypes()) + ")" + method.getReturnType();
    }
    private static String signature(MethodReference method) {
        return method.getDefiningClass() + "->" + method.getName() + prototype(method);
    }
    private static String signature(FieldReference field) {
        return field.getDefiningClass() + "->" + field.getName() + ":" + field.getType();
    }
    private static String flags(int access) { return "0x" + Integer.toHexString(access); }
    private static String sha256(Path file) throws Exception {
        MessageDigest digest = MessageDigest.getInstance("SHA-256");
        try (var input = Files.newInputStream(file)) {
            byte[] bytes = new byte[65536];
            int count;
            while ((count = input.read(bytes)) != -1) digest.update(bytes, 0, count);
        }
        return HexFormat.of().formatHex(digest.digest());
    }
    public static void main(String[] args) throws Exception {
        if (args.length != 2) throw new IllegalArgumentException("Usage: ExportDexSymbols <stock.apk> <output directory>");
        Path apk = Path.of(args[0]), directory = Path.of(args[1]);
        Files.createDirectories(directory);
        long classes = 0, methods = 0, fields = 0, references = 0;
        try (ZipFile zip = new ZipFile(apk.toFile());
             BufferedWriter classOut = gzip(directory.resolve("classes.tsv.gz"));
             BufferedWriter methodOut = gzip(directory.resolve("methods.tsv.gz"));
             BufferedWriter fieldOut = gzip(directory.resolve("fields.tsv.gz"));
             BufferedWriter referenceOut = gzip(directory.resolve("references.tsv.gz"))) {
            row(classOut,"dex","class","superclass","interfaces","access_flags");
            row(methodOut,"dex","owner","name","prototype","access_flags","registers","code_units","instructions","try_blocks");
            row(fieldOut,"dex","owner","name","type","access_flags");
            row(referenceOut,"caller","kind","target","count");
            var entries = Collections.list(zip.entries()).stream()
                    .filter(entry -> entry.getName().matches("classes[0-9]*\\.dex"))
                    .sorted(Comparator.comparing(entry -> entry.getName())).toList();
            if (entries.isEmpty()) throw new IllegalArgumentException("APK has no classes*.dex");
            for (var entry : entries) {
                byte[] bytes;
                try (var input = zip.getInputStream(entry)) { bytes = input.readAllBytes(); }
                var dex = new DexBackedDexFile(Opcodes.getDefault(), ByteBuffer.wrap(bytes));
                List<ClassDef> sorted = new ArrayList<>(dex.getClasses());
                sorted.sort(Comparator.comparing(ClassDef::getType));
                for (ClassDef cls : sorted) {
                    row(classOut,entry.getName(),cls.getType(),cls.getSuperclass(),String.join(",",cls.getInterfaces()),flags(cls.getAccessFlags()));
                    classes++;
                    for (var field : cls.getFields()) {
                        row(fieldOut,entry.getName(),cls.getType(),field.getName(),field.getType(),flags(field.getAccessFlags()));fields++;
                    }
                    for (Method method : cls.getMethods()) {
                        var implementation = method.getImplementation();
                        long instructions = 0, units = 0;
                        Map<String,Integer> edges = new TreeMap<>();
                        if (implementation != null) for (var instruction : implementation.getInstructions()) {
                            instructions++;units += instruction.getCodeUnits();
                            if (instruction instanceof ReferenceInstruction referenced) {
                                var reference = referenced.getReference();
                                if (reference instanceof MethodReference target)
                                    edges.merge("method\t" + signature(target), 1, Integer::sum);
                                else if (reference instanceof FieldReference target)
                                    edges.merge("field\t" + signature(target), 1, Integer::sum);
                            }
                        }
                        row(methodOut,entry.getName(),cls.getType(),method.getName(),prototype(method),flags(method.getAccessFlags()),
                                implementation == null ? null : implementation.getRegisterCount(),
                                implementation == null ? null : units, implementation == null ? null : instructions,
                                implementation == null ? null : implementation.getTryBlocks().size());
                        methods++;
                        for (var edge : edges.entrySet()) {
                            int separator = edge.getKey().indexOf('\t');
                            row(referenceOut,signature(method),edge.getKey().substring(0,separator),edge.getKey().substring(separator+1),edge.getValue());
                            references++;
                        }
                    }
                }
                System.out.println(entry.getName() + ": " + sorted.size() + " classes");
            }
        }
        String summary = "{\n  \"apk_sha256\": \"" + sha256(apk) + "\",\n  \"apk_bytes\": " + Files.size(apk)
                + ",\n  \"classes\": " + classes + ",\n  \"methods\": " + methods + ",\n  \"fields\": " + fields
                + ",\n  \"reference_edges\": " + references + "\n}\n";
        Files.writeString(directory.resolve("summary.json"), summary, StandardCharsets.UTF_8);
        System.out.println(summary);
    }
}