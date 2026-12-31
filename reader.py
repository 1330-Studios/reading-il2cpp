# Copyright 1330 Studios LLC
"""Lists the methods of a 64-bit Windows game and their compiled generic instances, with address and signature.

    python reader.py global-metadata.dat [GameAssembly.dll [type name | --slots | --helpers]]

With a type name it lists just that type, with its fields, constants and custom attributes. The first column
of a field has its offset. With --slots it lists the usage slots and what each one refers to. With --helpers
it lists the runtime functions that the methods call for class initialization, usage slots and exceptions.
Without the DLL it lists method names only. The field widths and offsets come from layouts.json.
"""
import json, re, struct, sys
from array import array
from bisect import bisect_left, bisect_right
from collections import Counter
from pathlib import Path

DATA = json.loads((Path(__file__).resolve().parent / "layouts.json").read_text("utf-8"))
ORDER = [layout["name"] for layout in DATA["layouts"]]
# What reading a wrong index, offset or loop of types raises.
DAMAGED = ValueError, LookupError, struct.error, RecursionError


def cut(data, at, size):
    """`size` bytes at `at`. A slice alone would come out shorter at the end of the data."""
    if at < 0 or size < 0 or at + size > len(data):
        raise ValueError(f"{size} bytes at {at:#x} are outside of the data")
    return data[at:at + size]


def number(data, at, size):
    return int.from_bytes(cut(data, at, size), "little")


def from_(layout, first):
    return ORDER.index(layout["name"]) >= ORDER.index(first)


# The metadata file

# Rows of these tables set the width of an index. `defdata` is the count of a byte table.
COUNTED = {"typedef": ["typeDefinitions"], "container": ["genericContainers"], "param": ["parameters"],
           "iface": ["interfaceOffsets"], "event": ["events"], "property": ["properties"], "nested": ["nestedTypes"],
           "method": ["methods"], "gparam": ["genericParameters"], "field": ["fields"],
           "defdata": ["fieldAndParameterDefaultValueData"],
           "spec": ["methodSpecsOnGenericType", "genericMethodSpecsOnType", "methodSpecs"],
           "adjustor": ["genericMethodFunctionsDefinitionsWithAdjustor"]}


def width(rows):
    return 1 if rows <= 0xFF else 2 if rows <= 0xFFFF else 4


class Metadata:
    """One file read as one layout. Raises ValueError if the header doesn't fit that layout."""

    def __init__(self, data, layout):
        self.data, self.layout = data, layout
        self.tables, self.start, self.size, self.rows, self.row = {}, {}, {}, {}, {}
        counted = layout["entryBytes"] == 12
        if len(data) < layout["headerBytes"]:
            raise ValueError("the header is cut off")
        for table in layout["tables"]:
            name, at = table["name"], table["headerOffset"]
            start, size = number(data, at, 4), number(data, at + 4, 4)
            if start + size > len(data) or (size and start < layout["headerBytes"]):
                raise ValueError(f"{name} doesn't fit in the file")
            self.tables[name], self.start[name], self.size[name] = table, start, size
            if counted:
                self.rows[name] = number(data, at + 8, 4)
        if self.start[layout["tables"][0]["name"]] != layout["headerBytes"]:
            raise ValueError("the header has another size")

        self.widths = {}
        if counted:
            self.widths = {k: width(sum(self.rows.get(t, 0) for t in v)) for k, v in COUNTED.items()}
            self.solve()
        for name, table in self.tables.items():
            at, fields = 0, {}
            for field in table["fields"]:
                size = field.get("bytes") or self.widths.get(field["widthBy"], 4)
                fields[field["name"]] = (at, size)
                at += size
            self.row[name] = (at or 1, fields)
            if not counted:
                self.rows[name] = self.size[name] // (at or 1)
            if fields and self.rows[name] * at != self.size[name]:
                raise ValueError(f"{name} has rows of another size")

        types = self.rows["typeDefinitions"]
        if self.rows["images"] != self.rows["assemblies"]:
            raise ValueError("images and assemblies have different row counts")
        if sum(self.get("images", "typeCount", i) for i in range(self.rows["images"])) != types:
            raise ValueError("the images don't add up to all types")
        # A method has usage kind 3 in 106 and kind 2 in 106.1, and a generic method has 6 and 5.
        if layout["name"] in ("106", "106.1"):
            kinds = {self.get("vtableMethods", "", r) >> 29 for r in range(self.rows["vtableMethods"])}
            own, other = ({3, 6}, {2, 5}) if layout["name"] == "106" else ({2, 5}, {3, 6})
            if kinds & other and not kinds & own:
                raise ValueError("the vtables use the other kinds")

    def solve(self):
        """Gets the widths that depend on the binary from the row sizes. Each pass can make the next one possible."""
        progress = True
        while progress:
            progress = False
            for name, table in self.tables.items():
                if not table["fields"] or not self.rows[name]:
                    continue
                unknown = [f["widthBy"] for f in table["fields"] if "widthBy" in f and f["widthBy"] not in self.widths]
                if len(set(unknown)) != 1:
                    continue
                known = sum(f.get("bytes") or self.widths.get(f["widthBy"], 0) for f in table["fields"])
                left = self.size[name] // self.rows[name] - known
                size = left // len(unknown)
                if size * len(unknown) != left or size not in (1, 2, 4):
                    raise ValueError(f"{name} has rows of another size")
                self.widths[unknown[0]] = size
                progress = True

    def get(self, table, field, row):
        """Table + row * row size + the widths before the field."""
        if row is None or not 0 <= row < self.rows[table]:
            raise ValueError(f"{table} has no row {row}")
        size, fields = self.row[table]
        at, bytes_ = fields[field]
        return number(self.data, self.start[table] + row * size + at, bytes_)

    def none(self, table, field, value):
        return value == (1 << 8 * self.row[table][1][field][1]) - 1

    def part(self, table):
        """The bytes of one table."""
        return self.data[self.start[table]:self.start[table] + self.size[table]]

    def text(self, offset):
        """A name. It has to start and end inside `strings`."""
        at, limit = self.start["strings"] + offset, self.start["strings"] + self.size["strings"]
        end = self.data.find(b"\0", at, limit) if 0 <= offset < self.size["strings"] else -1
        if end < 0:
            raise ValueError(f"no name at {offset:#x} in strings")
        return self.data[at:end]



# The binary

def struct64(name, unity):
    """Byte offsets of the members on 64-bit, and which of them are pointers."""
    found = next(s for s in DATA["structs"] if s["name"] == name and s["unity"] == unity)
    target = found["targets"].get("win64") or found["targets"]["linux64"]
    return {m["name"]: (bits // 8, m["kind"] == "pointer") for m, bits in zip(found["members"], target["bitOffsets"])}


class Binary:
    def __init__(self, data):
        self.data = data
        pe = number(data, 60, 4)
        if data[:2] != b"MZ" or data[pe:pe + 4] != b"PE\0\0":
            sys.exit("the second file isn't a Windows DLL")
        if number(data, pe + 24, 2) != 0x20B:
            sys.exit("the DLL isn't 64-bit")
        self.base = number(data, pe + 48, 8)
        self.end = self.base + number(data, pe + 80, 4)
        first = pe + 24 + number(data, pe + 20, 2)
        self.sections = []  # address, bytes in the file, bytes in memory, place in the file
        self.code, self.writable = [], []  # address, place in the file, end in the file
        for i in range(number(data, pe + 6, 2)):
            memory, va, stored, raw = struct.unpack_from("<4I", data, first + 40 * i + 8)
            cut(data, raw, min(memory, stored))
            self.sections.append((self.base + va, min(memory, stored), memory, raw))
            flags = number(data, first + 40 * i + 36, 4)
            for flag, chosen in (0x20000000, self.code), (0x80000000, self.writable):
                if flags & flag:
                    chosen.append((self.base + va, raw, raw + min(memory, stored)))
        self.sections.sort()
        self.starts = [s[0] for s in self.sections]
        self.addresses = self.relocations(number(data, pe + 176, 4), number(data, pe + 180, 4))
        self.listed = set(self.addresses)

    def relocations(self, rva, size):
        """Places of all words that hold an address, in ascending order."""
        out = array("Q")
        at = self.place(self.base + rva) if size else None
        end = (at or 0) + size
        if size and (at is None or self.place(self.base + rva + size - 1) != end - 1):
            raise ValueError("the relocations aren't in one section")
        while at and at + 8 <= end:
            page, bytes_ = struct.unpack_from("<2I", self.data, at)
            if bytes_ < 8:
                break
            if at + bytes_ > end:
                raise ValueError("the relocations are cut off")
            for x in struct.unpack_from(f"<{(bytes_ - 8) // 2}H", self.data, at + 8):
                if x >> 12 == 10:
                    out.append(self.base + page + (x & 0xFFF))
            at += bytes_
        return out

    def place(self, va):
        """Look an address up once, then use the result for the whole array."""
        i = bisect_right(self.starts, va) - 1
        if i >= 0 and va - self.starts[i] < self.sections[i][1]:
            return self.sections[i][3] + va - self.starts[i]
        return None

    def read(self, va, size, count=1):
        """`count` numbers at `va`. Bytes that the file doesn't store are 0, as in memory. None outside of a section."""
        i = bisect_right(self.starts, va) - 1
        if i < 0 or va + size * count > self.starts[i] + self.sections[i][2]:
            return None
        at = self.place(va)
        stored = max(0, self.sections[i][1] - (va - self.starts[i]))
        raw = b"" if at is None else self.data[at:at + min(size * count, stored)]
        return struct.unpack(f"<{count}{ {2: 'H', 4: 'I', 8: 'Q'}[size]}", raw.ljust(size * count, b"\0"))

    def need(self, va, size, count=1):
        """The same, for an address that has to be right."""
        found = self.read(va, size, count)
        if found is None:
            raise ValueError(f"{size * count} bytes at address {va:#x} are outside of the DLL")
        return found

    def export(self, name):
        """Address of an exported function, or None."""
        rva = number(self.data, number(self.data, 60, 4) + 136, 4)
        if not rva:
            return None
        rows, count, functions, names, ordinals = self.need(self.base + rva + 20, 4, 5)
        for i, at in enumerate(self.need(self.base + names, 4, count)):
            if self.text(self.base + at) == name:
                row, = self.need(self.base + ordinals + 2 * i, 2)
                if row >= rows:
                    raise ValueError(f"no export has row {row}")
                return self.base + self.need(self.base + functions + 4 * row, 4)[0]
        return None

    def text(self, va):
        """The text at `va`, or None if there's no zero byte within 1024 bytes and the section."""
        at = self.place(va)
        if at is None:
            return None
        _, stored, _, raw = self.sections[bisect_right(self.starts, va) - 1]
        end = self.data.find(b"\0", at, min(at + 1024, raw + stored))
        return None if end < 0 else self.data[at:end]

    def search(self, shape, count_name, known, nullable, test):
        """The known count is just before a pointer, so the relocations give every place where it can be.
        Read that one word at each, and the rest of the struct only if it matches."""
        at = shape[count_name][0]
        found = []
        for pointer in self.addresses:
            place = self.place(pointer - 8)
            if place is None or number(self.data, place, 8) != known:
                continue
            va = pointer - 8 - at
            values = {}
            for name, (offset, is_pointer) in shape.items():
                word = self.read(va + offset, 8)
                if word is None:
                    break
                word = word[0]
                listed = va + offset in self.listed
                if is_pointer and not (listed and self.base <= word < self.end or word == 0 and name in nullable):
                    break
                if not is_pointer and (listed or word >= 1 << 24):
                    break
                values[name] = word
            else:
                if test(values):
                    found.append((va, values))
        return found


# These are never null. The other addresses in the struct can be.
NEVER_NULL = ("genericMethodPointers", "invokerPointers", "codeGenModules", "methodPointers")


def registrations(meta, dll, exact=True):
    """Both structs, or None if this layout doesn't fit the binary. In the games `genericMethodPointersCount` had
    no spare entries. The runtime allows them, and then only exact=False finds the struct."""
    layout, types, images = meta.layout, meta.rows["typeDefinitions"], meta.rows["images"]
    fields = {meta.rows["fields"]} if not from_(layout, "21") else {meta.rows["fields"], types} \
        if layout["name"] == "21" else {types}
    shape = struct64("Il2CppMetadataRegistration", layout["metadataRegistration"])
    found = dll.search(shape, "typeDefinitionsSizesCount", types,
                       ("genericClasses", "metadataUsages", "alwaysInitMetadataUsages"),
                       lambda r: r["fieldOffsetsCount"] in fields)
    if len(found) != 1:
        return None
    reg = found[0]

    modules = from_(layout, "24.2")
    names = sorted(meta.text(meta.get("images", "nameIndex", i)) for i in range(images))
    methods = range(meta.rows["methods"])
    known = images if modules else 1 + max((x for x in (meta.get("methods", "methodIndex", m) for m in methods)
                                            if x < 1 << 31), default=-1)
    found = {}
    for unity in layout["codeRegistration"]:
        shape = struct64("Il2CppCodeRegistration", unity)
        # An entry of the generic method table: spec, pointer, invoker and, in some versions, an adjustor thunk.
        if from_(layout, "108"):
            codes = [meta.get(t, "methodIndex", r) for t in ("genericMethodFunctionsDefinitions",
                     "genericMethodFunctionsDefinitionsWithAdjustor") for r in range(meta.rows[t])]
        else:
            step = 4 if "genericAdjustorThunks" in shape else 3
            codes = dll.read(reg[1]["genericMethodTable"], 4, step * reg[1]["genericMethodTableCount"])
            if codes is None:
                continue
            codes = codes[1::step]
        generic = 1 + max(codes, default=-1)

        def test(c):
            if c["genericMethodPointersCount"] < generic or exact and c["genericMethodPointersCount"] != generic:
                return False
            return not modules or sorted(name for name, _ in module_names(dll, c)) == names
        nullable = [n for n in shape if n not in NEVER_NULL]
        for va, values in dll.search(shape, "codeGenModulesCount" if modules else "methodPointersCount",
                                     known, nullable, test):
            found[va] = values
    if len(found) != 1:
        return None
    code = found.popitem()

    # 27.1 and 27.2 differ in one bit. From 27.2 on the type entry of a value type has bit 31 set.
    if layout["name"] in ("27.1", "27.2"):
        entries = dll.need(reg[1]["types"], 8, reg[1]["typesCount"])
        value = next((t for t in range(types) if meta.get("typeDefinitions", "bitfield", t) & 1), None)
        if value is not None:
            flags = dll.need(entries[meta.get("typeDefinitions", "byvalTypeIndex", value)] + 8, 4)[0]
            if flags >> 31 != (layout["name"] == "27.2"):
                return None
    # The real counts must give the widths that the row sizes gave.
    for index, count in (("type", reg[1]["typesCount"]), ("ginst", reg[1]["genericInstsCount"]),
                         ("gcode", code[1]["genericMethodPointersCount"]), ("invoker", code[1]["invokerPointersCount"])):
        if meta.widths.get(index, width(count)) != width(count):
            return None
    return reg, code


def module_names(dll, code):
    """Name and address of each module."""
    for module in dll.read(code["codeGenModules"], 8, code["codeGenModulesCount"]) or ():
        name = dll.read(module, 8)
        yield (dll.text(name[0]) if name else None) or b"", module


# Methods

def type_names(meta):
    """Full names. A nested type gets the name of its owner in front."""
    count = meta.rows["typeDefinitions"]
    get = lambda field, t: meta.get("typeDefinitions", field, t)
    owner = {}
    for t in range(count):
        for i in range(get("nested_type_count", t)):
            owner[meta.get("nestedTypes", "", get("nestedTypesStart", t) + i)] = t

    def name(t):
        own = meta.text(get("nameIndex", t))
        if t in owner:
            return name(owner[t]) + b"/" + own
        space = meta.text(get("namespaceIndex", t))
        return space + b"." + own if space else own
    return name


def methods_of(meta):
    """Rows of `methods` for each type."""
    generated = {}
    if "generatedMethodTypeInfos" in meta.tables:  # from 110 on
        get = lambda field, r: meta.get("generatedMethodTypeInfos", field, r)
        for r in range(meta.rows["generatedMethodTypeInfos"]):
            generated[get("typeIndex", r)] = get("generatedMethodStart", r), get("generatedMethodCount", r)

    def rows(t):
        start, count = generated.get(t, (0, 0))
        first = meta.get("typeDefinitions", "methodStart", t)
        ordinary = meta.get("typeDefinitions", "method_count", t) - count
        if ordinary < 0:
            raise ValueError(f"type {t} has more generated methods than methods")
        return [*range(first, first + ordinary), *range(start, start + count)]
    return rows


def member_row(meta, t, start, count, index):
    """Row of a member that is given by its place within type `t`."""
    if index >= meta.get("typeDefinitions", count, t):
        raise ValueError(f"type {t} has no member {index}")
    return meta.get("typeDefinitions", start, t) + index


def token_row(meta, image, method):
    """Row number of the method's token, starting at 1."""
    if "token" in meta.row["methods"][1]:
        return meta.get("methods", "token", method) & 0xFFFFFF
    first = meta.rows["methods"] - meta.rows["generatedMethodTokens"]
    if method >= first:
        return meta.get("generatedMethodTokens", "", method - first) & 0xFFFFFF
    return method - meta.get("images", "methodStart", image) + 1


# Types

BASIC = {0x01: "void", 0x02: "bool", 0x03: "char", 0x04: "sbyte", 0x05: "byte", 0x06: "short", 0x07: "ushort",
         0x08: "int", 0x09: "uint", 0x0A: "long", 0x0B: "ulong", 0x0C: "float", 0x0D: "double", 0x0E: "string",
         0x16: "System.TypedReference", 0x18: "System.IntPtr", 0x19: "System.UIntPtr", 0x1B: "function*",
         0x1C: "object", 0xFF: "System.Type"}


class Types:
    """The entries of `types` in the binary. A type is known by the address of its entry."""

    def __init__(self, meta, dll, reg):
        self.meta, self.dll = meta, dll
        self.entries = dll.need(reg["types"], 8, reg["typesCount"])
        self.insts = dll.need(reg["genericInsts"], 8, reg["genericInstsCount"])
        self.sizes = reg["typeDefinitionsSizes"]
        # Later versions have pointers to the records. Counts can't tell, as a game can have as many fields as types.
        self.records = reg["typeDefinitionsSizes"] not in dll.listed
        self.byref = 29 if from_(meta.layout, "27.2") else 30
        self.definition_name = type_names(meta)
        self.known = {}

    def read(self, va):
        """What the entry points to, its attributes, its type code and whether it's a reference."""
        data, bits = self.dll.need(va, 8, 2)
        code = bits >> 16 & 0xFF
        if code not in (0x0F, 0x14, 0x15, 0x1D):
            data &= 0xFFFFFFFF
        return data, bits & 0xFFFF, code, bits >> self.byref & 1

    def definition(self, va):
        """Row of `typeDefinitions`, or None. Built-in types like `int` have one too."""
        data, _, code, _ = self.read(va)
        if code in (0x11, 0x12) or code in BASIC and code not in (0x1B, 0xFF):
            return data
        if code == 0x15:  # Il2CppGenericClass
            first = self.dll.need(data, 8)[0]
            return self.definition(first) if from_(self.meta.layout, "27.0") else first & 0xFFFFFFFF
        return None

    def name(self, va, arguments=((), ())):
        """`arguments` are the names that replace the type parameters of the class and of the method."""
        key = va, arguments
        if key not in self.known:
            data, _, code, byref = self.read(va)
            if code in BASIC:
                name = BASIC[code]
            elif code in (0x13, 0x1E):
                number_ = self.meta.get("genericParameters", "num", data)
                own = arguments[code == 0x1E]
                name = own[number_] if own else self.text(self.meta.get("genericParameters", "nameIndex", data))
            elif code == 0x0F:
                name = self.name(data, arguments) + "*"
            elif code == 0x1D:
                name = self.name(data, arguments) + "[]"
            elif code == 0x14:  # Il2CppArrayType
                of, rank = self.dll.need(data, 8, 2)
                name = self.name(of, arguments) + "[" + "," * ((rank & 0xFF) - 1) + "]"
            else:
                name = self.definition_name(self.definition(va)).decode("utf-8", "replace")
                if code == 0x15:
                    name += "<" + ", ".join(self.inst(self.dll.need(data + 8, 8)[0], arguments)) + ">"
            self.known[key] = name + "&" * byref
        return self.known[key]

    def inst(self, va, arguments=((), ())):
        """Names of the types in an Il2CppGenericInst."""
        count, at = self.dll.need(va, 8, 2)
        return tuple(self.name(t, arguments) for t in self.dll.need(at, 8, count & 0xFFFFFFFF))

    def text(self, offset):
        return self.meta.text(offset).decode("utf-8", "replace")

    def constant_code(self, index):
        if index < 0:
            raise ValueError(f"no type has index {index}")
        return self.value_code(self.entries[index])

    def value_code(self, va):
        """Type code of a value of this type. An enum has the one of its underlying type, and `int?` that of `int`."""
        data, _, code, _ = self.read(va)
        if code in (0x11, 0x15):
            t = self.definition(va)
            if code == 0x15 and self.definition_name(t) == b"System.Nullable`1":
                _, arguments = self.dll.need(self.dll.need(data + 8, 8)[0], 8, 2)
                return self.value_code(self.dll.need(arguments, 8)[0])
            if self.meta.get("typeDefinitions", "bitfield", t) >> 1 & 1:
                return self.constant_code(self.meta.get(
                    "typeDefinitions", "parentIndex" if from_(self.meta.layout, "35") else "elementTypeIndex", t))
        return code

    def index_name(self, index):
        if index < 0:
            raise ValueError(f"no type has index {index}")
        return self.name(self.entries[index])

    def raw_size(self, va):
        """Bytes of a field with attribute bit 0x100."""
        data, _, code, _ = self.read(va)
        if code != 0x11:
            return struct.calcsize("<" + PLAIN[code])
        if data >= self.meta.rows["typeDefinitions"]:
            raise ValueError(f"typeDefinitions has no row {data}")
        at = self.sizes + 16 * data if self.records else self.dll.need(self.sizes + 8 * data, 8)[0]
        return self.dll.need(at, 4)[0] - 16


# Constants, attributes and signatures
# Each function takes the bytes and a position. It returns what it read and the position after it.

PLAIN = {0x02: "?", 0x03: "H", 0x04: "b", 0x05: "B", 0x06: "h", 0x07: "H", 0x08: "i", 0x09: "I",
         0x0A: "q", 0x0B: "Q", 0x0C: "f", 0x0D: "d"}


def plain(data, at, code):
    value, = struct.unpack_from("<" + PLAIN[code], data, at)
    text = character(value) if code == 0x03 else str(value).lower() if code == 0x02 \
        else f"{value:.9g}" if code == 0x0C else str(value)
    return text, at + struct.calcsize("<" + PLAIN[code])


def character(unit):
    return "'" + ("\\'" if unit == 0x27 else json.dumps(chr(unit))[1:-1]) + "'"


def quoted(raw):
    # Half of a surrogate pair is allowed in a C# string.
    return json.dumps(raw.decode("utf-8", "surrogatepass"))


def old_value(data, at, code):
    """A constant through 27. The length of a string counts UTF-16 units, and the text is UTF-8."""
    if code in PLAIN:
        return plain(data, at, code)
    if code != 0x0E:
        return "null", at
    units, at = number(data, at, 4), at + 4
    start = at
    while units > 0:
        first = data[at]
        at += 1 if first < 0x80 else 2 if first < 0xE0 else 3 if first < 0xF0 else 4
        units -= 2 if first >= 0xF0 else 1
    if units:
        raise ValueError("a string has another length")
    return quoted(cut(data, start, at - start)), at


def compressed(data, at):
    first = data[at]
    if first < 0x80:
        return first, at + 1
    if first < 0xC0:
        return int.from_bytes(cut(data, at, 2), "big") & 0x3FFF, at + 2
    if first < 0xE0:
        return int.from_bytes(cut(data, at, 4), "big") & 0x1FFFFFFF, at + 4
    if first == 0xF0:
        return number(data, at + 1, 4), at + 5
    if first >= 0xFE:
        return 0xFFFFFF00 + first, at + 1
    raise ValueError(f"no number starts with {first:#x}")


def signed(data, at):
    value, at = compressed(data, at)
    return (-(value >> 1) - 1 if value & 1 else value >> 1), at


def tag(data, at):
    """Type code, and the index of the type if it's an enum."""
    if data[at] != 0x55:
        return (data[at], None), at + 1
    index, at = signed(data, at + 1)
    return (0x55, index), at


def tag_name(of, types):
    return types.index_name(of[1]) if of[0] == 0x55 else {0x1D: "array"}.get(of[0]) or BASIC.get(of[0], "object")


def value(data, at, code, types):
    """A value from 29 on whose type is known."""
    if code == 0x08:
        n, at = signed(data, at)
        return str(n), at
    if code == 0x09:
        n, at = compressed(data, at)
        return str(n), at
    if code in PLAIN:
        return plain(data, at, code)
    if code == 0x0E:
        n, at = signed(data, at)
        return ("null", at) if n == -1 else (quoted(cut(data, at, n)), at + n)
    if code == 0xFF:
        n, at = signed(data, at)
        return ("null" if n == -1 else f"typeof({types.index_name(n)})"), at
    if code == 0x1D:
        n, at = signed(data, at)
        if n == -1:
            return "null", at
        of, at = tag(data, at)
        mixed, at = data[at], at + 1
        if n < 0 or n > len(data):
            raise ValueError(f"an array can't have {n} elements")
        items = []
        for _ in range(n):
            item, at = tagged(data, at, types) if mixed else tag_value(data, at, of, types)
            items.append(item)
        return f"new {tag_name(of, types)}[] {{{', '.join(items)}}}", at
    if code in (0x12, 0x15, 0x1C):
        return "null", at
    raise ValueError(f"no constant has type code {code:#x}")


def tag_value(data, at, of, types):
    if of[0] != 0x55:
        return value(data, at, of[0], types)
    text, at = value(data, at, types.constant_code(of[1]), types)
    return f"({types.index_name(of[1])}){text}", at


def tagged(data, at, types):
    of, at = tag(data, at)
    return tag_value(data, at, of, types)


def attributes(data, at, types):
    """All attributes of one member, from 29 on: constructor, arguments, fields and properties."""
    count, at = compressed(data, at)
    constructors = struct.unpack_from(f"<{count}I", data, at)
    at += 4 * count
    out = []
    for constructor in constructors:
        counts = []
        for _ in range(3):
            n, at = compressed(data, at)
            counts.append(n)
        lists = [], [], []
        for which, n in enumerate(counts):
            for _ in range(n):
                text, at = tagged(data, at, types)
                if which == 0:
                    lists[0].append(text)
                    continue
                member, at = signed(data, at)
                owner = None  # the attribute's own type
                if member < 0:
                    member = -member - 1
                    owner, at = compressed(data, at)
                lists[which].append((member, owner, text))
        out.append((constructor, *lists))
    return out, at


def signature(data, at, size):
    """Entries of `types` for the return value and the parameters, in 112. `size` is the width of a type index."""
    returns = number(data, at, size)
    count, at = compressed(data, at + size)
    return returns, [number(data, at + size * i, size) for i in range(count)], at + size * count


# What a type and its members say

class Members:
    def __init__(self, meta, dll, reg, code):
        self.meta, self.dll, self.reg, self.code = meta, dll, reg, code
        self.types = Types(meta, dll, reg)
        self.modern = from_(meta.layout, "29.0")
        self.values = meta.part("fieldAndParameterDefaultValueData")
        self.packed = meta.part("attributeData") if self.modern else b""
        self.signatures = meta.part("methodSigs") if "methodSigs" in meta.tables else b""
        # In 5.3.3 to 5.3.5 the game fills the list at startup.
        self.unfilled = self.types.records and from_(meta.layout, "20") and not any(dll.need(reg["fieldOffsets"], 4, reg["fieldOffsetsCount"]))
        self.defaults = {
            table: {meta.get(table, key, r): r for r in range(meta.rows[table])}
            for table, key in (("fieldDefaultValues", "fieldIndex"), ("parameterDefaultValues", "parameterIndex"))}

    def constant(self, table, member, raw_type=None):
        """The default value of a field or parameter as text, or None if it has none."""
        meta, r = self.meta, self.defaults[table].get(member)
        if r is None:
            return None
        offset = meta.get(table, "dataIndex", r)
        if meta.none(table, "dataIndex", offset):
            return "null"
        if raw_type is not None:
            return "bytes " + cut(self.values, offset, self.types.raw_size(raw_type)).hex()
        index = meta.get(table, "typeIndex", r)
        code = self.types.constant_code(index)
        if code not in PLAIN and code not in (0x0E, 0x1D):  # only null is known for these, and that has no data
            return f"unknown value of {self.types.index_name(index)}"
        return (value(self.values, offset, code, self.types) if self.modern else old_value(self.values, offset, code))[0]

    def signature(self, method):
        """The types and the first row in `parameters`."""
        meta = self.meta
        first = meta.get("methods", "parameterStart", method)
        if "methodSigs" in meta.tables:
            at = meta.get("methods", "methodSigOffset", method)
            return *signature(self.signatures, at, meta.widths["type"])[:2], first
        rows = range(first, first + meta.get("methods", "parameterCount", method))
        return meta.get("methods", "returnType", method), [meta.get("parameters", "typeIndex", p) for p in rows], first

    def method(self, method, instance=(None, None)):
        """`instance` has the two entries of `genericInsts`, for the class and the method."""
        meta, types = self.meta, self.types
        both = tuple(() if i is None else types.inst(types.insts[i]) for i in instance)
        angle = lambda names: "<" + ", ".join(names) + ">" if names else ""
        owner = types.definition_name(meta.get("methods", "declaringType", method)).decode("utf-8", "replace")
        returns, parameters, first = self.signature(method)
        shown = []
        for i, t in enumerate(parameters):
            default = self.constant("parameterDefaultValues", first + i)
            shown.append(f"{types.name(types.entries[t], both)} {types.text(meta.get('parameters', 'nameIndex', first + i))}"
                         + (f" = {default}" if default is not None else ""))
        return (f"{types.name(types.entries[returns], both)} {owner}{angle(both[0])}::"
                f"{types.text(meta.get('methods', 'nameIndex', method))}{angle(both[1])}({', '.join(shown)})")

    def field(self, field):
        types = self.types
        va = types.entries[self.meta.get("fields", "typeIndex", field)]
        raw = types.read(va)[1] & 0x100
        default = self.constant("fieldDefaultValues", field, va if raw else None)
        return types.name(va), types.text(self.meta.get("fields", "nameIndex", field)), default

    def offset(self, t, field):
        """Offset of a field and whether it's thread static. The offset is None if the file doesn't have it."""
        meta, dll, types = self.meta, self.dll, self.types
        flags = types.read(types.entries[meta.get("fields", "typeIndex", field)])[1]
        at = self.reg["fieldOffsets"]
        if types.records:
            at += 4 * field
        else:
            at = dll.need(at + 8 * t, 8)[0]
            at = at and at + 4 * (field - meta.get("typeDefinitions", "fieldStart", t))
        found = dll.need(at, 4)[0] if at else 0
        thread = found >> 31 == 1
        open_ = not meta.none("typeDefinitions", "genericContainerIndex",
                              meta.get("typeDefinitions", "genericContainerIndex", t))
        # A constant has no place. An instance field is never at 0, as the object header is there.
        if flags & 0x40 or found == 0xFFFFFFFF or not found and (open_ or not flags & 0x10 or self.unfilled):
            return None, thread
        return found & 0x7FFFFFFF, thread

    def token(self, table, kind, image, row):
        """From 110 on most tokens are left out and count from the image's first row."""
        if "token" in self.meta.row[table][1]:
            return self.meta.get(table, "token", row)
        if table == "methods":
            return kind << 24 | token_row(self.meta, image, row)
        first = {"typeDefinitions": "typeStart", "fields": "fieldStart", "properties": "propertyStart",
                 "events": "eventStart"}[table]
        return kind << 24 | row - self.meta.get("images", first, image) + 1

    def attributes(self, table, kind, image, row):
        """The attributes of one member as text. From 21 to 27 the file has their types only."""
        meta, types = self.meta, self.types
        ranges = "attributeDataRanges" if self.modern else "attributesInfo"
        if ranges not in meta.tables:
            return []
        if "customAttributeIndex" in meta.row[table][1]:
            r = meta.get(table, "customAttributeIndex", row)
            if meta.none(table, "customAttributeIndex", r):
                return []
        else:
            first = meta.get("images", "customAttributeStart", image)
            rows = range(first, first + meta.get("images", "customAttributeCount", image))
            token, at = self.token(table, kind, image, row), lambda r: meta.get(ranges, "token", r)
            i = bisect_left(rows, token, key=at)
            if i == len(rows) or at(rows[i]) != token:
                return []
            r = rows[i]
        if not self.modern:
            start = meta.get(ranges, "start", r)
            return [f"[{types.index_name(meta.get('attributeTypes', '', i))}]"
                    for i in range(start, start + meta.get(ranges, "count", r))]
        found, at = attributes(self.packed, meta.get(ranges, "startOffset", r), types)
        if at != meta.get(ranges, "startOffset", r + 1):
            raise ValueError(f"the attributes in row {r} don't end where the next ones start")
        return [self.attribute(*a) for a in found]

    def attribute(self, constructor, arguments, fields, properties):
        meta, types = self.meta, self.types
        by_usage, inst = from_(meta.layout, "104"), None
        if by_usage:
            kind, index = constructor >> 29, (constructor & 0x1FFFFFFF) >> 1
            plain_, generic = (2, 5) if from_(meta.layout, "106.1") else (3, 6)
            if not constructor & 1 or kind not in (plain_, generic):
                raise ValueError(f"{constructor:#x} isn't a constructor")
            constructor, inst, _ = self.spec(index) if kind == generic else (index, None, None)
        own = meta.get("methods", "declaringType", constructor)
        shown = list(arguments)
        for table, start, count, members in (("fields", "fieldStart", "field_count", fields),
                                             ("properties", "propertyStart", "property_count", properties)):
            for member, owner, text in members:
                t = own if owner is None else types.definition(types.entries[owner]) if by_usage else owner
                row = member_row(meta, t, start, count, member)
                shown.append(f"{types.text(meta.get(table, 'nameIndex', row))} = {text}")
        name = types.definition_name(own).decode("utf-8", "replace")
        if inst is not None:  # a generic attribute
            name += "<" + ", ".join(types.inst(types.insts[inst])) + ">"
        return f"[{name}({', '.join(shown)})]"

    # Entry, spec, method.

    def spec(self, s):
        """The method and the entries of `genericInsts` for its class and for itself."""
        if not from_(self.meta.layout, "108"):
            if s >= self.reg["methodSpecsCount"]:
                raise ValueError(f"methodSpecs has no row {s}")
            method, *insts = self.dll.need(self.reg["methodSpecs"] + 12 * s, 4, 3)
            return method, *(None if i == 0xFFFFFFFF else i for i in insts)
        for table in SPECS:
            if s < self.meta.rows[table]:
                fields = self.meta.row[table][1]
                return self.meta.get(table, "methodDefinitionIndex", s), *(
                    self.meta.get(table, f, s) if f in fields else None for f in ("classIndexIndex", "methodIndexIndex"))
            s -= self.meta.rows[table]
        raise ValueError("the spec tables have no such row")

    def instances(self):
        """Address and spec of each compiled generic method."""
        meta, code = self.meta, self.code
        pointers = self.dll.need(code["genericMethodPointers"], 8, code["genericMethodPointersCount"])
        if from_(meta.layout, "108"):
            for table in "genericMethodFunctionsDefinitions", "genericMethodFunctionsDefinitionsWithAdjustor":
                for r in range(meta.rows[table]):
                    yield pointers[meta.get(table, "methodIndex", r)], self.spec(meta.get(table, "genericMethodIndex", r))
            return
        step = 4 if "genericAdjustorThunks" in code else 3
        table = self.dll.need(self.reg["genericMethodTable"], 4, step * self.reg["genericMethodTableCount"])
        for i in range(0, len(table), step):
            yield pointers[table[i + 1]], self.spec(table[i])


# Usage slots

OLD_KINDS = ("", "class", "type", "method", "field", "string", "generic method", "field data")
NEW_KINDS = ("", "class", "method", "field", "string", "generic method", "field data")
SPECS = "methodSpecsOnGenericType", "genericMethodSpecsOnType", "methodSpecs"


def slots(meta, dll, members):
    """Address, kind and index of each slot. A type address among the slots has the kind "type" and no index.
    From 27 on this searches the writable data for two or more slots in a row. It can't find a slot on its own,
    and other data that looks like two slots would be listed too."""
    if not from_(meta.layout, "27.0"):
        if "metadataUsagePairs" not in meta.tables:
            return
        named = {meta.get("metadataUsagePairs", "destinationIndex", r): meta.get("metadataUsagePairs", "encodedSourceIndex", r)
                 for r in range(meta.rows["metadataUsagePairs"])}
        if not named:
            return
        # metadataUsagesCount can be too low.
        places = dll.need(members.reg["metadataUsages"], 8, max(named, default=-1) + 1)
        for place, word in sorted(named.items()):
            if not word >> 29:
                raise ValueError(f"slot {place} has no kind")
            yield places[place], OLD_KINDS[word >> 29], word & 0x1FFFFFFF
        return
    kinds = NEW_KINDS if from_(meta.layout, "106.1") else OLD_KINDS
    specs = sum(meta.rows[t] for t in SPECS) if from_(meta.layout, "108") else members.reg["methodSpecsCount"]
    types = members.reg["typesCount"]
    counts = {"class": types, "type": types, "method": meta.rows["methods"], "field": meta.rows["fieldRefs"],
              # From 35 on the last row only marks the end.
              "string": meta.rows["stringLiterals"] - from_(meta.layout, "35"), "generic method": specs, "field data": meta.rows["fieldRefs"]}
    limits = [counts.get(k, 0) for k in kinds] + [0] * (8 - len(kinds))
    entries = set(members.types.entries) if kinds is NEW_KINDS else ()
    is_slot = lambda w: w & 1 and w < 1 << 32 and (w & 0x1FFFFFFF) >> 1 < limits[w >> 29]
    for va, at, end in dll.writable:
        words = array("Q", dll.data[at:at + (end - at) // 8 * 8])
        inside = lambda i: 0 <= i < len(words) and (is_slot(words[i]) or words[i] in entries)
        done = 0
        for i in range(len(words) - 1):
            if i < done or not (is_slot(words[i]) and is_slot(words[i + 1])):
                continue
            first = i
            while first > done and inside(first - 1):
                first -= 1
            done = i
            while inside(done):
                done += 1
            for j in range(first, done):
                word = words[j]
                yield va + 8 * j, *((kinds[word >> 29], (word & 0x1FFFFFFF) >> 1) if is_slot(word) else ("type", None))


def literal(meta, r):
    start = meta.get("stringLiterals", "dataIndex", r)
    if "length" in meta.row["stringLiterals"][1]:
        end = start + meta.get("stringLiterals", "length", r)
    else:  # from 35 on
        end = meta.get("stringLiterals", "dataIndex", r + 1)
    if not start <= end <= meta.size["stringLiteralData"]:
        raise ValueError(f"string {r} doesn't fit in stringLiteralData")
    at = meta.start["stringLiteralData"]
    return quoted(meta.data[at + start:at + end])


def slot_text(meta, dll, members, address, kind, index):
    types = members.types
    if index is None:
        return types.name(dll.need(address, 8)[0])
    if kind in ("class", "type"):
        return types.index_name(index)
    if kind == "method":
        return members.method(index)
    if kind == "string":
        return literal(meta, index)
    if kind == "generic method":
        method, *instance = members.spec(index)
        return members.method(method, instance)
    owner = types.entries[meta.get("fieldRefs", "typeIndex", index)]
    field = member_row(meta, types.definition(owner), "fieldStart", "field_count", meta.get("fieldRefs", "fieldIndex", index))
    return f"{types.name(owner)}::{types.text(meta.get('fields', 'nameIndex', field))}"


# Runtime functions that methods call

def helpers(meta, dll, members):
    """Address, name and how many of the matching calls go there. Generated code has the same few instructions
    around these calls each time, so the most common target is the function. There can be several for throw."""
    places = {place for place, _, _ in slots(meta, dll, members)} if from_(meta.layout, "27.0") else ()
    votes = {name: Counter() for name in ("class init", "usage init", "throw", "null throw", "index throw")}
    raise_ = dll.export(b"il2cpp_raise_exception")

    def target(data, at, va):
        """Where the call or jump at `at` goes. Jumps there are followed."""
        for _ in range(8):
            va += 5 + int.from_bytes(data[at + 1:at + 5], "little", signed=True)
            data, at = dll.data, dll.place(va)
            if at is None or data[at] != 0xE9:
                break
        return va if at is not None else None

    def calls(va):
        """Functions that the start of this one calls."""
        at = dll.place(va)
        if at is None:
            return set()
        body = dll.data[at:at + 96].split(b"\xcc\xcc")[0]
        return {target(dll.data, at + i, va + i) for i in range(len(body) - 4) if body[i] in (0xE8, 0xE9)} - {None}

    for va, at, end in dll.code:
        code = dll.data[at:end]

        def vote(name, i):
            found = target(code, i, va + i)
            if found:
                votes[name][found] += 1
        # cmp dword [class + cctor_finished], 0; jne; (mov;) call
        for m in re.finditer(rb"\x83(?:[\xb8-\xbb\xbd-\xbf]|\xbc\x24).\0\0\0\0\x75.(?:[\x48\x49]\x8b.)?(?=\xe8)", code, re.S):
            vote("class init", m.end())
        # lea rcx, [slot]; call. Through 24.5 it's mov ecx, [number]; call; mov byte [flag], 1.
        if from_(meta.layout, "27.0"):
            for m in re.finditer(rb"\x48\x8d\x0d(....)(?=\xe8)", code, re.S):
                if va + m.end() + int.from_bytes(m[1], "little", signed=True) in places:
                    vote("usage init", m.end())
        elif from_(meta.layout, "19"):
            for m in re.finditer(rb"\x8b\x0d....(?=\xe8....\xc6\x05....\x01)", code, re.S):
                vote("usage init", m.end())
        for m in re.finditer(rb"\xe8....\xcc", code, re.S):
            vote("throw", m.start())
        # test r, r; je. cmp index, [array + 24]; jae. The jump goes to the call.
        for name, shape in (("null throw", rb"[\x48\x4d]\x85[\xc0\xc9\xd2\xdb\xe4\xed\xf6\xff](?:\x74|\x0f\x84)"),
                            ("index throw", rb"\x3b(?:(?![\x44\x4c\x54\x5c\x64\x6c\x74\x7c])[\x40-\x7f]|"
                                            rb"[\x44\x4c\x54\x5c\x64\x6c\x74\x7c]\x24)\x18(?:\x73|\x0f\x83)")):
            for m in re.finditer(shape, code):
                size = 4 if code[m.end() - 2] == 0x0F else 1
                i = m.end() + size + int.from_bytes(code[m.end():m.end() + size], "little", signed=True)
                if name == "null throw" and code[i:i + 2] == b"\x33\xc9":  # xor ecx, ecx
                    i += 2
                if 0 <= i <= len(code) - 5 and code[i] == 0xE8 and (name == "index throw" or code[i + 5:i + 6] == b"\xcc"):
                    vote(name, i)
    if raise_:
        near = calls(raise_) | {raise_}
        named = {votes[name].most_common(1)[0][0] for name in ("null throw", "index throw") if votes[name]}
        votes["throw"] = Counter({va: n for va, n in votes["throw"].items() if va not in named and near & (calls(va) | {va})})
    for name, found in votes.items():
        top = found.most_common()
        for va, count in top if name == "throw" else top[:1]:
            if count >= max(20, top[0][1] / 10):  # a few matches can be chance
                yield va, name, f"{count} of {found.total()}"


def show(address, image_name, text):
    print(f"{address:#x}" if address else "-", image_name.decode("utf-8", "replace"), text, sep="\t")


def main(meta, dll, reg, code, wanted):
    name, rows = type_names(meta), methods_of(meta)
    members = Members(meta, dll, reg, code) if dll else None
    pointers = {}
    if dll and from_(meta.layout, "24.2"):
        shape = struct64("Il2CppCodeGenModule", meta.layout["codeGenModule"])
        for module_name, module in module_names(dll, code):
            count = dll.need(module + shape["methodPointerCount"][0], 4)[0]
            pointers[module_name] = dll.need(dll.need(module + shape["methodPointers"][0], 8)[0], 8, count) if count else ()
    elif dll:
        pointers = dll.need(code["methodPointers"], 8, code["methodPointersCount"])

    total = with_code = 0
    images = {}
    for image in range(meta.rows["images"]):
        image_name = meta.text(meta.get("images", "nameIndex", image))
        first = meta.get("images", "typeStart", image)
        for t in range(first, first + meta.get("images", "typeCount", image)):
            if wanted and not (wanted.endswith(meta.text(meta.get("typeDefinitions", "nameIndex", t))) and name(t) == wanted):
                continue
            images[t] = image_name
            full = name(t).decode("utf-8", "replace")
            notes = lambda *member: "".join(a + " " for a in members.attributes(*member)) if wanted and dll else ""
            if wanted and dll:
                show(0, image_name, notes("typeDefinitions", 0x02, image, t) + full)
                start = meta.get("typeDefinitions", "fieldStart", t)
                for f in range(start, start + meta.get("typeDefinitions", "field_count", t)):
                    of, field, default = members.field(f)
                    offset, thread = members.offset(t, f)
                    static = members.types.read(members.types.entries[meta.get("fields", "typeIndex", f)])[1] & 0x50 == 0x10
                    print("-" if offset is None else f"{offset:#x}", image_name.decode("utf-8", "replace"),
                          notes("fields", 0x04, image, f) + "thread " * thread + "static " * static + f"{of} {full}::{field}"
                          + (f" = {default}" if default is not None else ""), sep="\t")
                for table, kind, start, count in (("properties", 0x17, "propertyStart", "property_count"),
                                                  ("events", 0x14, "eventStart", "event_count")):
                    start = meta.get("typeDefinitions", start, t)
                    for r in range(start, start + meta.get("typeDefinitions", count, t)):
                        own = members.types.text(meta.get(table, "nameIndex", r))
                        show(0, image_name, notes(table, kind, image, r) + f"{full}::{own}")
            for m in rows(t):
                address = 0
                if dll and from_(meta.layout, "24.2"):
                    row = token_row(meta, image, m)
                    address = pointers[image_name][row - 1] if row else 0
                elif dll:
                    index = meta.get("methods", "methodIndex", m)
                    address = 0 if meta.none("methods", "methodIndex", index) else pointers[index]
                total += 1
                with_code += address != 0
                own = meta.text(meta.get("methods", "nameIndex", m)).decode("utf-8", "replace")
                show(address, image_name, notes("methods", 0x06, image, m) + members.method(m) if dll else f"{full}::{own}")
    print(f"{total} methods" + (f", {with_code} with code" if dll else ""), file=sys.stderr)
    if dll:
        total = with_code = 0
        for address, (m, *instance) in members.instances():
            t = meta.get("methods", "declaringType", m)
            if t in images:
                total += 1
                with_code += address != 0
                show(address, images[t], members.method(m, instance))
        print(f"{total} generic instances, {with_code} with code", file=sys.stderr)


def run(args):
    if not 1 <= len(args) <= 3:
        sys.exit(__doc__)
    data = Path(args[0]).read_bytes()
    dll = Binary(Path(args[1]).read_bytes()) if len(args) > 1 else None
    wanted = args[2].encode() if len(args) > 2 else None
    if number(data, 0, 4) != 0xFAB11BAF:
        sys.exit("the first file isn't a metadata file, or it's encrypted")

    # The stored version stands for several layouts, so keep every one that fits.
    fits, reasons = [], []
    for layout in DATA["layouts"]:
        if number(data, 4, 4) in layout["stored"]:
            try:
                fits.append(Metadata(data, layout))
            except DAMAGED as error:
                reasons.append(f"layout {layout['name']}: {error}")
    if not fits:
        sys.exit("\n".join(reasons) or f"unknown version {number(data, 4, 4)}")
    reg = code = None
    if dll:
        found = []
        for exact in True, False:
            for meta in fits if not found else ():
                try:
                    both = registrations(meta, dll, exact)
                except DAMAGED as error:
                    if exact:
                        reasons.append(f"layout {meta.layout['name']}: {error}")
                    continue
                if both:
                    found.append((meta, both))
        if len(found) != 1:
            sys.exit("\n".join([f"{len(found)} layouts have registration structs in the DLL. It could be packed.", *reasons]))
        fits, (reg, code) = [found[0][0]], found[0][1]
        print(f"metadata registration {reg[0]:#x}, code registration {code[0]:#x}", file=sys.stderr)
        reg, code = reg[1], code[1]
    print("layout " + " or ".join(meta.layout["name"] for meta in fits), file=sys.stderr)
    if wanted == b"--helpers":
        for found in helpers(fits[0], dll, Members(fits[0], dll, reg, code)):
            show(found[0], found[1].encode(), found[2])
    elif wanted == b"--slots":
        members = Members(fits[0], dll, reg, code)
        for address, kind, index in slots(fits[0], dll, members):
            show(address, kind.encode(), slot_text(fits[0], dll, members, address, kind, index))
    else:
        main(fits[0], dll, reg, code, wanted)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    try:
        run(sys.argv[1:])
    except DAMAGED as error:
        sys.exit(f"stopped, the files don't fit together or are damaged: {error}")
