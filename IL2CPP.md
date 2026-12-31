# What an IL2CPP game looks like

Unity's IL2CPP converts a game's C# to C++ and compiles it. The information you want back is split between two files.

- **`global-metadata.dat`** describes the types, methods, fields and parameters, along with their names, strings, constants and attributes. It contains no code or addresses.
- **The binary** (`GameAssembly.dll`, `libil2cpp.so`, ...) contains the code and tables that map methods to addresses and types to layouts.

You need both files. Row indices and tokens link them.

[LAYOUTS.md](LAYOUTS.md) lists the metadata fields of every layout in order with their widths, and the offsets in the binary's structs. `layouts.json` has the same data for a program to read, along with the structs in memory.

Everything here is about 64-bit games unless it says otherwise. The metadata file has the same format for 32-bit games, but none were tested. In the binary pointers take 4 bytes and counts have no padding. LAYOUTS.md gives both sets of offsets.

## The metadata file

Little-endian, no padding inside rows.

| Offset | Bytes | Value |
| --- | --- | --- |
| 0 | 4 | `0xFAB11BAF` |
| 4 | 4 | Stored version |
| 8 | 8 or 12 for each table | File offset, size in bytes, and from 38 on the number of rows |

The first table starts immediately after the header. Every other nonempty table starts on a 4-byte boundary, usually the first one after the previous table. In the games from 29 on, constant data started on an 8-byte boundary. For a given version, the tables always appear in the same order in the header.

The stored version alone doesn't identify the layout. Unity changed layouts without changing the version number. Of the 30 layouts, seven use 24, three use 27, and two each use 29 and 31. Layouts 106 and 106.1 can each be stored as 106 or 107. If you know the game's Unity version, [this table](LAYOUTS.md#the-30-layouts) gives the layout.

| Layouts | How to distinguish them |
| --- | --- |
| 24.0, 24.1, 24.1b, 24.2, 24.4 | Header size and row sizes in `images` and `assemblies`. A table size alone can fit two row sizes, but both tables have the same number of rows |
| 24.2 and 24.3, 24.4 and 24.5, 27.0 and 27.1, 29.0 and 29.1, 31.0 and 31.1 | Nothing in the metadata file distinguishes these pairs. Check the [code registration layout](#layout-of-the-two-structs), its `genericMethodPointersCount` and the module names |
| 27.1 and 27.2 | Neither test works. Starting in 27.2, a value type's type entry has bit 31 set in the word after `data` |
| 106 and 106.1 | Check the kinds in `vtableMethods`. A method has kind 3 in 106 and kind 2 in 106.1. 106.1 also contains the 16 words of the 106 metadata registration, so a match fits both layouts. If the 18 words of 106.1 don't match anywhere, you can rule out 106.1 |

There are three kinds of tables.

- **Fixed-format rows** all have the same record type within a table. Examples include `typeDefinitions`, `methods`, `fields`, `parameters` and `images`.
- **Lists of numbers** have references to them from other rows. `interfaces` lists types and `nestedTypes` lists type definitions. From 19 on, each entry in `vtableMethods` is a 4-byte [usage value](#how-code-refers-to-metadata) for a method, a generic method or a [special value](#special-values-in-vtables). Version 16 has [its own form](#special-values-in-vtables).
- **Byte tables** store several kinds of data. `strings` and, from 27 on, `windowsRuntimeStrings` contain null-terminated UTF-8 strings. `stringLiteralData` also uses UTF-8, but the rows give the offsets and there's no terminator. `fieldAndParameterDefaultValueData` and `attributeData` hold encoded values. In 112, `methodSigs` stores return and parameter types.

Rows refer to other rows by index. All bits set means none. Through 35, indices take 4 bytes except for `constraintsStart`, which takes 2. From 38 on, many indices take 1, 2 or 4 bytes depending on the target table's row count, so **row size depends on the file**. Version 38 introduced variable widths for types, type definitions and generic containers. Version 39 added parameters, and later versions added more. Some indices never shrink, including `vtableStart` and image and assembly indices.

### Widths that depend on the binary

Some counts are only in the binary, such as those of `types`, `genericInsts`, `genericMethodPointers` and `invokerPointers`. The type count sets the width of type indices from 38 on. The other three set widths in the metadata from 108 on, so a row's size can depend on the binary. You can still get them from the header:

1. Pick a table that has rows and only one unknown width.
2. Divide its size by its row count to get the row size.
3. Subtract the widths you know.
4. Divide what's left by the number of fields with the unknown width.

| Width | Take it from the first of these with rows |
| --- | --- |
| `type` | `interfaceOffsets`, `typeDefinitions`, `methods`, `fields`, `parameters`. In 112 `methods` and `parameters` have no such field |
| `invoker` | `invokerIndices` |
| `ginst` | `methodSpecsOnGenericType`, `genericMethodSpecsOnType`, `methodSpecs` |
| `gcode`, after `invoker` | `genericMethodFunctionsDefinitions`, `genericMethodFunctionsDefinitionsWithAdjustor` |

The other widths come from row counts in the header, and [LAYOUTS.md](LAYOUTS.md#tables) says which. With all of them you can locate both structs. The actual counts must give you the same widths.

### How the rows hang together

| Row of | Fields | Lead to |
| --- | --- | --- |
| `images` | `typeStart`, `typeCount` | `typeDefinitions` |
| `typeDefinitions` | `methodStart`, `method_count` | `methods` |
| `typeDefinitions` | `fieldStart`, `field_count` | `fields` |
| `typeDefinitions` | `propertyStart`, `property_count` | `properties` |
| `typeDefinitions` | `eventStart`, `event_count` | `events` |
| `typeDefinitions` | `vtableStart`, `vtable_count` | `vtableMethods` |
| `typeDefinitions`, `methods` | `genericContainerIndex` | `genericContainers` |
| `methods` | `parameterStart`, `parameterCount` | `parameters` |
| `genericContainers` | `genericParameterStart`, `type_argc` | `genericParameters` |
| many tables | `nameIndex`, `namespaceIndex` | an offset in `strings` |

From 110 on, `methodStart` leads only to a type's ordinary methods, `method_count - generatedMethodCount` of them. The generated ones start at `generatedMethodStart` in the type's row of `generatedMethodTypeInfos`. A type without a row there has no generated methods.

Generated methods occupy the last rows of `methods` from 110 on. There's one per row of `generatedMethodTokens`, which stores their tokens in the same order. A type with generated methods has bit 19 of `bitfield` set and one row in `generatedMethodTypeInfos`. Its `typeIndex` points to the type definition and `generatedMethodStart` to a row in `methods`. The type's `method_count` includes generated methods, which come last. Ordinary methods start at `methodStart`, or that field is none if there aren't any. Token rows follow the same order within an image. Ordinary methods occupy the first token rows and are contiguous in `methods`. All generated methods have higher token rows.

In the games for 110 and 112, these types got generated methods:

- `Finalize` appeared on classes with bit 5 of `bitfield` set (imported or Windows Runtime), such as classes marked `ComImport`, even if they defined their own methods. Attribute classes with that bit didn't get it. The base classes of COM objects and delegates had the bit and got the method too.
- The base class of COM objects got `ToString` only in the game with the `IStringable` interface.
- The activation factory interface got `ActivateInstance`.
- The compiler generated every method on classes that adapt Windows Runtime collections to .NET collections, such as `IIterableToIEnumerableAdapter`.

In 112, look up `returnType` and `parameterCount` in `methodSigs` at the method's `methodSigOffset`. The return type comes first, then the parameter count and the parameter types. If bit 14 of `iflags` is set, the return value also has a row in `parameters` immediately before `parameterStart`. That row doesn't belong to a parameter and its `nameIndex` has all bits set. In this case `parameterStart` is always an index. An index takes 1 byte for up to 255 rows and 2 bytes for up to 65,535, so with exactly that many rows, one past the last row is the same number as none. If bit 14 is clear, all bits set means there are no rows.

Images specify a starting row and a count. The ranges for `typeStart`, `customAttributeStart`, `rgctxRangesStart` and `staticConstructorStart` are contiguous across images, even when an image has no rows. In that case the count is 0 and the start is the first row of the next nonempty image. For `exportedTypeStart`, a count of 0 means the start is none.

There's a list of types whose static constructors run at startup. In the games it had the non-generic types with the `Il2CppEagerStaticClassConstruction` attribute, even one without a static constructor. From 27.0 through 106.1, the image's module stores the list in `staticConstructorTypeIndices`. A 0 terminates the list and a pointer of 0 means it's empty. From 108 on, the list is a metadata table and `images` gives each image's range. Both formats list `typeDefinitions` indices in ascending order.

`typeInlineArrays` has one row per type marked `InlineArray` from 104 on, including generic types, and those types have bit 17 of `bitfield` set. Each row gives the type definition index and element count. Inline arrays are value types, and C# requires exactly one instance field. Layout 112 adds `typeExplicitSizes`, which gives the size set by `StructLayout` in the same way.

`windowsRuntimeTypeNames` has one row per type with a Windows Runtime name. Rows are sorted by index into `types` and give a name offset in `windowsRuntimeStrings` (in `strings` before 27). The types are classes, value types and generic instances. Names can repeat and aren't sorted, so you can binary search by type only. Games without Windows Runtime types have no rows.

- Each owner gives the starting row and row count for its members. Each member has one owner.
- In layout 20 the starting index can be missing. An imported interface can have an `interface_offsets_count` but no starting index (`interfaceOffsetsStart` is none). The rows exist in the table, but nothing references them. Treat the count as 0. An interface has `0x20` set in `flags`, and an imported or Windows Runtime type has `0x20` set in `bitfield`.
- A method refers back to its type through `declaringType`. Fields have no such reference.
- Type order doesn't match member order. To find a field's type, build an index or scan all types.
- Property and event accessor indices count from the type's first method.
- `returnType`, `parentIndex` and most fields named `typeIndex` index `types` in the binary. The exceptions are `typeInlineArrays`, `typeExplicitSizes` and `generatedMethodTypeInfos`, where `typeIndex` is a row of `typeDefinitions`. In the first two it still has the width that `typesCount` gives.

Default values have separate tables, `fieldDefaultValues` and `parameterDefaultValues`, sorted by member index. Only members with a default have a row. In 104 and 105 the last row of `fieldDefaultValues` is a sentinel. Its `fieldIndex` is `0x7FFFFFFF`, its type is none and its `dataIndex` equals the data size. There's no such row in `parameterDefaultValues` or in any other layout.

For custom attributes, `attributeDataRanges` (from 29 on) stores the token and starting data offset for each member with attributes. The next row's offset marks the end of the data. Tokens increase within each image but can go down between images. From 21 to 27 the metadata contains only attribute types. The arguments are in the code. The last row of `attributeDataRanges` belongs to no image and only marks the end, regardless of its token. The games used `0x20000000`. The last row of `stringLiterals` serves the same purpose from 35 on, when the format stops storing lengths. A literal's length is then the next row's `dataIndex` minus its own.

Constants and attributes are encoded. Decode a default value with the `typeIndex` in its own row, since a parameter's row can name a different type than `parameters` does. A `dataIndex` of none means null. In the games checked, the row of an enum member already named the underlying type. In attributes an enum has type code `0x55`, followed by the index of the enum's type. To find the underlying type, look at its type definition. Bit 1 of `bitfield` marks an enum, and `elementTypeIndex` through 31 or `parentIndex` from 35 on gives the underlying type.

A field with attribute bit `0x100` stores raw array bytes instead. For a value type the size is `instance_size` in `typeDefinitionsSizes` minus the object header, and for a primitive type it's the size of that type. From 29 on the bytes start on an 8-byte boundary and can have padding after them. Before that they can start anywhere. Look for those attributes in the binary, on the `Il2CppType` referenced by the field's `typeIndex`.

| Type of the constant | Through 27 | From 29 on |
| --- | --- | --- |
| `bool`, `sbyte`, `byte` | 1 byte | The same |
| `char`, `short`, `ushort` | 2 bytes | The same |
| `int`, `uint` | 4 bytes | Compressed, signed or unsigned |
| `long`, `ulong`, `double` | 8 bytes | The same |
| `float` | 4 bytes | The same |
| `string` | 4-byte length in UTF-16 code units, then UTF-8 | Compressed length in bytes, then UTF-8 |

Numbers that aren't compressed are little-endian, and nothing aligns the values. A default value of `T?` (`System.Nullable`) that isn't null is stored like one of `T`, although its `typeIndex` leads to the generic instance. Constants of other types are null, except that from 29 on an array can have a value.

From 29 on, constants and attributes store 32-bit integers, string and array lengths, type indices, member indices and attribute counts in compressed form. The constructor indices at the start of a member's attributes take 4 bytes each, and type indices in `methodSigs` have the width that `typesCount` gives. The first byte of a compressed number gives the size.

| First byte | Bytes | Value |
| --- | --- | --- |
| `00` to `7F` | 1 | The byte itself |
| `80` to `BF` | 2 | The low 14 bits, big-endian |
| `C0` to `DF` | 4 | The low 29 bits, big-endian |
| `F0` | 5 | The next 4 bytes, little-endian |
| `FE` | 1 | `0xFFFFFFFE` |
| `FF` | 1 | `0xFFFFFFFF` |

No other first byte is valid.

For a signed number, `0xFFFFFFFF` means the lowest 32-bit integer. Otherwise shift the value right by one to get `n`. The number is `n` if bit 0 was clear and `-n - 1` if it was set. Lengths and type indices are signed, and -1 means null. The parameter count in `methodSigs` is unsigned.

The attributes of one member are stored like this from 29 on:

| Part | Encoding |
| --- | --- |
| Number of attributes | Unsigned |
| Constructor of each attribute | 4 bytes each. A row of `methods` through 39, and a [usage value](#how-code-refers-to-metadata) from 104 on |
| For each attribute, the number of arguments, fields and properties | Three unsigned numbers |
| Its arguments | A value each |
| Its fields, then its properties | A value each, followed by a signed index of the member |

The index counts from the first field or property of the attribute's type. A negative index `i` means the member belongs to a base type. Its position there is `-(i + 1)`, and an unsigned number follows with the type. Unlike the other type indices here it has no value for null. That's a row of `typeDefinitions` through 39 and an entry of `types` from 104 on.

A value starts with its type code in one byte, and an enum's type index after that. The value itself is stored like a constant of that type. An array (`0x1D`) starts with its length, and a null array ends there. Otherwise the type of its elements and one more byte follow. If that byte is 1, each element starts with its own type. A `System.Type` (`0xFF`) is stored as a type index. Any other class can only be null, and then nothing follows its type code.

These are the type codes, in the binary as well:

| | | | |
| --- | --- | --- | --- |
| `01` void | `08` `int` | `0F` pointer | `18` `IntPtr` |
| `02` `bool` | `09` `uint` | `11` value type | `19` `UIntPtr` |
| `03` `char` | `0A` `long` | `12` class | `1B` function pointer |
| `04` `sbyte` | `0B` `ulong` | `13` type parameter | `1C` `object` |
| `05` `byte` | `0C` `float` | `14` array | `1D` array with one dimension |
| `06` `short` | `0D` `double` | `15` generic instance | `1E` method type parameter |
| `07` `ushort` | `0E` `string` | `16` typed reference | |

Tokens come from the original .NET assembly. The high byte identifies the table and the other three give the row, starting at 1. The tables are `00` module, `02` type, `04` field, `06` method, `08` parameter, `14` event, `17` property and `20` assembly. Tokens are unique within an image but can repeat across the file. In version 16 a method token is just the row. A few methods had row 0 in 22, 23 and 24.0. From 24.2 on, each image used every row from 1 through its method count exactly once. From 110 on, most tokens are implicit. Count from the first row of the image (`typeStart`, `methodStart`, `fieldStart`, `propertyStart` and `eventStart` in `images`). Read generated method tokens from `generatedMethodTokens`. In 112 a parameter's token is `0x08000000` plus its row in `parameters` plus 1. That count runs through the whole file, and rows for return values count too.

### Bits in the flags

`flags` of a type, a method and a generic parameter and `iflags` of a method hold the attributes that .NET defines in ECMA-335, II.23.1 (`TypeAttributes`, `MethodAttributes`, `GenericParamAttributes` and `MethodImplAttributes`). Unity adds two bits to `iflags`.

| Bit of `iflags` | Meaning |
| --- | --- |
| 14 | The return value has a row in `parameters`, in 112 |
| 15 | The method is marked `UnmanagedCallersOnly`, from Unity 2023.2 on |

`bitfield` of a type is Unity's own.

| Bits | From | Meaning |
| --- | --- | --- |
| 0 | 16 | Value type |
| 1 | 16 | Enum |
| 2 | 16 | Has a method named `Finalize` without parameters, its own or an inherited one. The one in `System.Object` doesn't count |
| 3 | 16 | Has a static constructor |
| 4 | 16 | Blittable |
| 5 | 20 | Imported or Windows Runtime |
| 6 to 9 | 20 | Packing size, as a code. 0 to 8 stand for 0, 1, 2, 4, 8, 16, 32, 64 and 128 |
| 10 | Unity 2019.4 | The packing size is the default |
| 11 | Unity 2019.4 | The class size is the default |
| 12 to 15 | Unity 2019.4 | The packing size that was specified, with the same codes |
| 16 | Unity 2021.2 | `ref struct` |
| 17 | 104 | Inline array |
| 18 | 110 | Implements `IDynamicInterfaceCastable` |
| 19 | 110 | Has generated methods |

In 16 and 19 there's no bit for imported types and the packing size is in bits 5 to 8. The other bits are 0 in versions before the one listed. Through 2021.3 and in 2022.1, bits 6 to 9 give 1 for every type with an explicit layout, whatever it declares.

Every enum and every type that extends `ValueType` has bit 0 set, except `System.Enum` and `__Il2CppFullySharedGenericType`, which appears in 29.1, 31.1 and the later layouts. No game had a type with bit 18.

### What holds in a valid file

These hold in files as Unity writes them. The runtime accepts more than that, such as methods with row 0, so a modified game can fail some of these tests and still run.

- Tables start after the header and fit inside the file. Rows fill their tables exactly. For byte tables, ignore the count and check offsets against the byte size.
- Each row index and each range given by a start and count must fit in the target table or indicate none. A count of 0 allows any start. The two exceptions described above are the last row of `fieldDefaultValues` in 104 and 105 and imported interfaces in 20.
- Every name except a return value's name in 112 starts inside `strings`. The last byte of `strings` is zero. From 27 on, Windows Runtime type names use `windowsRuntimeStrings` instead. If both the string table and the name table are nonempty, the string table must also end in a zero byte. An empty string table makes every such name invalid.
- Each type index is none or less than the type count in the binary.
- Each method references the type that lists it, and that type must list the method.
- Default value keys and `fieldMarshaledSizes` keys are strictly increasing. So are the type indices in `windowsRuntimeTypeNames`, `typeInlineArrays`, `typeExplicitSizes` and `generatedMethodTypeInfos`.
- From 110 on, a type has a row in `generatedMethodTypeInfos` exactly when bit 19 of `bitfield` is set. That row points into the final rows of `methods`. No type starts before its image's first rows. Within each image, ordinary methods are contiguous and generated methods have higher tokens.
- The ranges given by `typeStart`, `customAttributeStart`, `rgctxRangesStart` and `staticConstructorStart` in `images` have no gaps, even for empty images.
- Types listed for eager static construction belong to their image, have no generic parameters and appear in ascending order.
- An inline array is a value type with bit 17 of `bitfield` set and a field, and has at least one element. Every type with that bit has a row in `typeInlineArrays`.
- From 24.2 on, each image's method tokens have the method kind and use each row from 1 through the method count exactly once.
- In 112 every signature must decode successfully. Any unnamed row in `parameters` belongs to a return value.
- Each `vtableMethods` entry encodes a method, a generic method or a special value supported by that version.
- Each type belongs to exactly one image.
- A type or method and its generic container reference each other. The container's parameters reference it in order.
- Accessor indices are less than the type's method count.
- Literals and attribute data fit in their tables. Attribute data is in order, and so are literals from 35 on. The end marks are no larger than the tables they belong to. Attribute tokens increase within an image, as do `rgctxRanges` tokens from 108 on. No two images share an attribute row, and none has the end mark.
- From 108 on, `invokerIndices` has one row per method, image by image, and `invokerIndicesStart` is where each image begins.

## The binary

Start with two structs.

- **`Il2CppCodeRegistration`** holds code pointers. Through 24.1b, `methodPointers` has one entry per method with code. From 24.2 on, `codeGenModules` has one module per image, each with its own list. The struct also includes `genericMethodPointers`, `invokerPointers` and other tables.
- **`Il2CppMetadataRegistration`** includes `types`, `genericInsts`, `genericMethodTable`, `methodSpecs`, `fieldOffsets` and `typeDefinitionsSizes`. From 108 on `genericMethodTable` and `methodSpecs` are in the metadata instead. In all four layouts, `typeDefinitionsSizesCount` is the number of type definitions.

`fieldOffsets` is a list of pointers, one for each type definition. Each leads to a list of 4-byte offsets, so a field's offset is `fieldOffsets[type][field - fieldStart]`. Through Unity 5.3.6 and in 5.4.0 it's a single list with one offset for each field, and `typeDefinitionsSizes` holds the records themselves instead of pointers to them.

- An instance field's offset includes the object header, 16 bytes on 64-bit and 8 on 32-bit. This is true for value types too, so subtract the header to get the offset within the bare value.
- A static field's offset is within the class's `static_fields`. If bit 31 is set, the field is thread static. In the games through 2017.4 such a field has just `FFFFFFFF`, without an offset, except where the whole list is zero on disk. In the games from 2018.4 on, clear bit 31 to get its offset in the thread's own storage. Only fields of generic type definitions can still have `FFFFFFFF`.
- Constants take no space. An open generic type can have 0 for all its fields.
- In 5.3.3 to 5.3.5 the list can be all zero on disk, as the game fills it at startup.

### Layout of the two structs

Word indices start at 0 on 64-bit systems. Counts occupy 4 bytes with zero padding to fill the word, except `metadataUsagesCount` and `alwaysInitMetadataUsagesCount`, which are 8-byte numbers.

`Il2CppMetadataRegistration`, layouts 19 to 106, 16 words:

| Words | Count, then address of |
| --- | --- |
| 0, 1 | `genericClasses`, may be null |
| 2, 3 | `genericInsts` |
| 4, 5 | `genericMethodTable` |
| 6, 7 | `types` |
| 8, 9 | `methodSpecs` |
| 10, 11 | `fieldOffsets`. The count is the number of type definitions except through Unity 5.3.6 and in 5.4.0, when it counts fields |
| 12, 13 | `typeDefinitionsSizes`. The count is the number of type definitions |
| 14, 15 | `metadataUsages`, may be null |

The other shapes:

| Layout | Words | Difference |
| --- | --- | --- |
| 16 | 16 | `methodReferences` at 10 and 11, so `fieldOffsets` at 12 and `typeDefinitionsSizes` at 14. No `metadataUsages` |
| 106.1 | 18 | `alwaysInitMetadataUsages` at 16 and 17, may be null. It lists addresses of usage slots |
| 108 and later | 14 | No `genericMethodTable` and no `methodSpecs`, which are in the metadata now. `types` at 4, `fieldOffsets` at 6, `typeDefinitionsSizes` at 8, `metadataUsages` at 10, `alwaysInitMetadataUsages` at 12 |

In a search you can treat the other counts as less than `2^24`.

`Il2CppCodeRegistration` has had twelve layouts. [LAYOUTS.md](LAYOUTS.md) lists each one with its Unity versions. In games, `genericMethodPointers`, `invokerPointers` and `codeGenModules` (`methodPointers` before 24.2) are never null in any of them. Any other address can be null. The count you know in advance is `codeGenModulesCount`. Before 24.2 it's `methodPointersCount`, one more than the highest `methodIndex`.

| Layouts | Shape of `Il2CppCodeRegistration` in Unity |
| --- | --- |
| 16, 19, 20 | 5.3.0 to 5.3.4 |
| 21 | 5.3.5, or 5.3.6 to 5.4.6. Both match because only the meaning of words 2 and 3 changed |
| 22 | 5.5.0 to 5.5.6 |
| 23, 24.0, 24.1 | 5.6.0 to 2018.4.17 |
| 24.1, 24.1b | 2018.4.18 to 2018.4.36 |
| 24.2 | 2019.1.0 to 2019.3.6 |
| 24.3, 24.4 | 2019.3.7 to 2019.4.20 and 2020.1.0 to 2020.1.18 |
| 24.5 | 2019.4.21 to 2019.4.41 |
| 27.0 | 2020.2.0 to 2020.2.3 |
| 27.1, 27.2, 29.0, 31.0 | 2020.2.4 to 2022.1.0b6, and all of 2021. Layout 31.0 is 2021.3.40 and later |
| 29.1, 31.1, 35 and later | 2022.1.0b7 to 6000.7.0. Layout 31.1 starts at 2022.3.33 |

In every game `genericMethodPointersCount` was one more than the highest code index in the generic method table. The runtime only requires each index to be less than the count, so test for that if you expect a modified game.

Each `genericMethodTable` row contains 4-byte indices into `methodSpecs`, `genericMethodPointers` and `invokerPointers`, in that order. In Unity 2019.4.21 to 2019.4.41 and from 2020.2.4 through layout 106.1 there's also an adjustor thunk index, so an entry takes 16 bytes. In the others it takes 12. Each `methodSpecs` row contains three indices, one for the method and two into `genericInsts` (class first, then method). `-1` means none. The class index is none exactly when the class is non-generic. The method index can be none even for a generic method. Each `genericInsts` entry points to a 4-byte count followed one word later by a pointer to an array of that many `Il2CppType` pointers.

In every version, the first word of a module points to its null-terminated name. [LAYOUTS.md](LAYOUTS.md) has the rest. The `adjustorThunks`, `reversePInvokeWrapperIndices` and `rgctxRanges` lists are sorted by token. A `reversePInvokeWrapperIndices` row starts with the token. It took 8 bytes in the game for 2019.1.0 and 24 in the one for 2019.3.6, both in layout 24.2. The headers have the larger row from 2019.3.0 on. To tell them apart, read the list with both sizes and keep the one where every row starts with a method token and the tokens never go down. A method with multiple wrappers has one row per wrapper. From 108 on, `rgctxRanges` is in the metadata.

### Types and methods of shared generic code

Shared generic code gets its types and methods from a list, usually called the RGCTX. A row in `rgctxRanges` gives the token of a type or method and its part of that list. The list is `rgctxs` in the module from 24.2 through 106.1 and `rgctxValues` in the metadata from 108 on. Through 24.1b it's the metadata table `rgctxEntries`, and types and methods have a start and count of their own. Each entry has a kind and a value.

| Kind | Meaning | Value |
| --- | --- | --- |
| 1 | Type | Entry of `types` |
| 2 | Class | Entry of `types` |
| 3 | Method | Entry of `methodSpecs`. From 108 on, an index that spans the three spec tables |
| 4 | Array | Unity's runtime ignores it |
| 5 | Constrained call | Through Unity 6000.5, a type and the usage value of a method. From 6000.6 on, only the type |
| 6 | Constrained call, from 6000.6 on | Usage value of the method |
| 7 | Field offset, from 108 on | Entry of `types` |
| 8 | Field offset, from 108 on | Position among the type's fields |

From Unity 6000.6 on, kinds 5 and 6 come in pairs. From 108 on, so do 7 and 8. Both rows of a pair fill the same slot at runtime. From 24.2 through 27.1, an entry in the binary holds the value itself and takes 8 bytes. From 27.2 through Unity 6000.5, it holds a pointer to the value and takes 16 bytes. From 6000.6.0a5 on the headers have entries of 8 bytes, so layout 106 has both sizes and 106.1 only the smaller one. In the metadata an entry of `rgctxEntries` takes 8 bytes, 4 for the kind and 4 for the value. One of `rgctxValues` takes 5, 1 for the kind and 4 for the value.

### How they are found

There are no symbols for these structs, but you know one or two counts. The type definition count appears twice in `Il2CppMetadataRegistration`, except in Unity 5.3.0 through 5.3.6 and 5.4.0, where it appears once alongside the field count. `Il2CppCodeRegistration` contains the image count (the method pointer count before 24.2). Small image counts often match elsewhere. Check the module names and `genericMethodPointersCount` to identify it.

How you find a method's address depends on the Unity version.

| Version | Address |
| --- | --- |
| up to 24.1b | `methodPointers[methodIndex]`. A `methodIndex` of -1 means the method has no code |
| from 24.2 on | `module.methodPointers[row of the token - 1]`, in the module that has the name of the image. A null pointer or a row of 0 means the method has no code |

Module order doesn't match image order.

If no method of a module has code, its `methodPointers` can lie in the part of `.data` that the file doesn't store and Windows fills with zeros. Read those entries as null.

The invoker, which the runtime uses to call a method by reflection, is an entry of `invokerPointers`. All bits set means there's none.

| Version | Index of the invoker |
| --- | --- |
| up to 24.1b | `invokerIndex` in the method's row |
| 24.2 to 106.1 | `module.invokerIndices[row of the token - 1]` |
| from 108 on | Row `invokerIndicesStart` of the image plus the row of the token minus 1, in the metadata table `invokerIndices` |

For generic methods, each instance with code has its own row in `genericMethodTable`. The spec identifies the method and gives the type arguments for both the class and the method. Some specs have no row, and many instances share an address. A row can also have no code. Its index then leads to a null pointer, as entry 0 of `genericMethodPointers` was in every game. From 108 on, these tables are in the metadata. A single index spans `methodSpecsOnGenericType`, `genericMethodSpecsOnType` and `methodSpecs` in that order. `genericMethodFunctionsDefinitions` has a companion table for entries with an adjustor thunk.

Each `types` entry points to an `Il2CppType` containing a pointer-sized data field followed by attributes and a type code. The code tells you how to interpret the data. For a class, value type or built-in type like `int`, it's a type definition index. For a type parameter (`13` and `1E`) it's a row of `genericParameters`. A pointer or an array with one dimension (`0F` and `1D`) has the address of the element's `Il2CppType`, and an array with more (`14`) that of an `Il2CppArrayType`. A generic instance (`15`) has the address of an `Il2CppGenericClass`. Its first member is a row of `typeDefinitions` before 27 and the address of an `Il2CppType` from 27 on. In the 4 bytes after the data, `byref` is bit 30 before 27.2 and bit 29 from 27.2 on. The type definition's own type has the same code and points back to the same row, even for built-ins. That applies to the codes `0x01` through `0x0E`, `0x11`, `0x12`, `0x16`, `0x18`, `0x19` and `0x1C`.

The relocations of a Windows DLL list every location in its data that contains an address, so you know which words are pointers.

### Other platforms

This section wasn't tested. The tables are the same on other platforms, but you read pointers differently.

| File | Before you read a pointer |
| --- | --- |
| ELF (Android, Linux) | Apply the relocations. With types like `R_AARCH64_RELATIVE` and `R_X86_64_RELATIVE` the word in the file can be 0, as the relocation has the value. Android builds can pack relocations in `DT_ANDROID_REL`, `DT_ANDROID_RELA` or `DT_RELR` tables |
| Mach-O (iOS, macOS) | Pick one architecture if the file has several. With `LC_DYLD_CHAINED_FIXUPS` pointers are encoded, and the segment's `pointer_format` says how. In formats 2 and 6 bits 0 to 35 are the target, bits 36 to 43 the top byte of the pointer (usually 0), bits 51 to 62 the distance to the next pointer in units of 4 bytes, and bit 63 marks an import. The target is an address in format 2 and an offset from the start of the image in format 6. The arm64e formats place these bits elsewhere. Apple's `mach-o/fixup-chains.h` has them all |
| NSO (Switch) | Decompress the segments, then apply the relocations |
| WebAssembly | Data addresses are positions in linear memory, which the data segments fill. A method pointer is an index in the function table |

On 32-bit ARM, bit 0 of a method address is set for Thumb code. On ARM64 an address in code is usually built by two instructions, `adrp` and then `add` or `ldr`.

### What the runtime relies on

This is from the source of Unity's runtime for 6000.0.52 (`libil2cpp`, stored version 31). Other versions can differ.

It reads these without checking them, or checks them only with assertions, which release builds can leave out:

- Tables fit in the file, and indices and ranges fit in their tables.
- Methods and types refer to each other, and accessors are methods of their type.
- Names end with a zero byte, and attribute data ends where the next one starts.
- Default values, `fieldMarshaledSizes`, attribute tokens within an image, `adjustorThunks`, `rgctxRanges` and `reversePInvokeWrapperIndices` are sorted, as it uses binary search on them.
- A type definition's own type leads back to it, and the value type bit is right.
- Each image has a module with its name.
- Specs, generic instances and invokers exist.

These were true in the games, but nothing in that source needs them:

- `genericMethodPointersCount` and a module's `methodPointerCount` have no spare entries. The runtime only needs indices to be below the count.
- Method tokens use every row of an image once.
- The ranges of images have no gaps and don't overlap.
- The usage slots form one block.
- Nearly everything that's new from 104 on.

## How code refers to metadata

Method code loads a pointer from a usage slot in writable data instead of embedding type names or indices. The runtime fills the slot on first use.

| Version | How to interpret a slot |
| --- | --- |
| 16 | There are no such tables. Vtables have a form of their own |
| 19 to 24.5 | `metadataUsagePairs` gives the slot index and what to put there. `metadataUsages` in the binary gives the slot address. Bits 0 to 28 hold the referenced index and bits 29 to 31 the kind. Vtables use the same format. The slots themselves are zero until the game runs. `metadataUsagesCount` can be too high or too low, so only use slots that a pair names |
| from 27 on | Until the runtime fills the slot, bit 0 is set, bits 1 to 28 hold the index and bits 29 to 31 hold the kind. From 106.1 on, a type slot starts with the value of its entry in `types` instead, the address of the `Il2CppType` |

The kind tells you which table to index.

| Kind up to 106 | From 106.1 on | What | Rows of |
| --- | --- | --- | --- |
| 1 | 1 | Class | `types` |
| 2 | | Type | `types` |
| 3 | 2 | Method | `methods` |
| 4 | 3 | Field | `fieldRefs` |
| 5 | 4 | String literal | `stringLiterals` |
| 6 | 5 | Generic method | `methodSpecs`. From 108 on, the three spec tables as one list |
| 7 | 6 | Data of a field | `fieldRefs` |

A word in this format with any other kind isn't a slot. The index must be below the number of rows. For string literals from 35 on it must be below that number minus one, as the last row only marks the end.

The code tells you for certain where a slot is, as an instruction loads from it. You can also find the slots by scanning the data, which relies on what the games showed. There the slots form one block in writable data, with no gaps through 106. From 106.1 on, type slots appear among the others. Find two adjacent encoded slots and take the entire run of slots and type addresses around them. Then keep searching, as nothing in the runtime requires a single block. This can't find a slot that has no other slot next to it. At the very edge you can't distinguish a type address from another address beside it. Unrelated words can look like slots, but no two of them were adjacent. In `fieldRefs`, `fieldIndex` is relative to the type's first field.

### Special values in vtables

From 27 on, vtable entries use the same format as slots, so every nonzero entry has bit 0 set. Kind 0 means no method. Through 27.2 the entire entry was 0 in every game. From 29 on, bit 0 is set here as well and the number tells you why the method is missing.

| Number | Entry | Meaning | Layouts | Seen in |
| --- | --- | --- | --- | --- |
| 0 | 0, from 29 on 1 | No method | all | every game before 104, none from 104 on |
| 1 | 3 | Ambiguous. Two interfaces supply bodies for the same method and the type doesn't choose one | from 29 on | 31.1, 112 |
| 2 | 5 | The same for a static method | from 104 on | 112 |
| 3 | 7 | No method. Appears where 0 appeared before 104 | from 104 on | every game from 104 on |
| 4 | 9 | Missing implementation of a static method required by the interface | from 104 on | 112 |

In Unity 2022.3.20, 2022.3.49 and 6000.0.52, `GlobalMetadataFileInternals.h` defines 0 and 1 as `kIl2CppInvalidMetadataUsageNoData` and `kIl2CppInvalidMetadataUsageAmbiguousMethod`. The public runtime for 6000.5.6 adds `kIl2CppInvalidMetadataUsageAmbiguousStaticMethod` (2), `kIl2CppInvalidMetadataUsageEntryPointNotFound` (3) and `kIl2CppInvalidMetadataUsageStaticEntryPointNotFound` (4).

In version 16 a vtable entry of 0 means no method. Otherwise bits 0 to 30 are an index into `methodReferences` in the binary, which gives another index. That one refers to `methodSpecs` if bit 31 of the entry is set and to `methods` if it's clear.

## What the code looks like

- Each method that has code is an ordinary native function. An instance method takes `this` first. Then come the parameters and last a `const MethodInfo*`, which can be null if neither the method nor its class is generic.
- A static method has no `this`. Through Unity 2018.2 it has an unused first parameter in that place.
- In a value type's method, `this` is a pointer to the bare value or to the boxed object, depending on where you got the address. A pointer from `methodPointers` takes the bare value in 5.3.0 to 5.3.5, the boxed object from 5.3.6 through layout 24.4 and in 27.0, and the bare value in layout 24.5 and from 27.1 on. A pointer from `adjustorThunks` always takes the boxed object.
- Large return values follow the platform's calling convention. On x64 the caller passes a hidden pointer as the first argument, ahead of `this`. On Windows that's for every struct whose size isn't 1, 2, 4 or 8 bytes, so a 3-byte one uses it too. On ARM64 the pointer is in `x8`.
- A method that uses slots checks a byte on entry and fills them the first time it runs.
- Before accessing a static field or calling a static method on a class with a static constructor, the code checks whether the class is initialized. If it isn't, the code calls the runtime. The 4-byte number it checks is `cctor_finished` in `Il2CppClass`, called `cctor_finished_or_no_cctor` from Unity 2021.2 on. `layouts.json` has its offset for the Unity versions it covers. Through Unity 2021.1 the code tests the `has_cctor` bit of the class first and skips the check if it's 0. [Finding init and throw](#finding-init-and-throw) shows how to find the call. The class comes from a usage slot. After the first check on a path, subsequent checks are no-ops with one exception. While the static constructor is running, the runtime call returns immediately on the thread that runs it, and the flag stays 0. Other threads wait in the call until the constructor is done.
- Object accesses usually have null checks and array accesses have bounds checks. Reading a field of `this` often has none. Failure calls a function that throws `NullReferenceException` or `IndexOutOfRangeException`, which the game can catch. The null function doesn't return, so what follows its call is usually unrelated code. The same goes for the index function from Unity 2021.2 on. Through 2021.1 there are two calls for the index: the first creates the exception and returns it, and the second throws it. `Il2CppSetOption` can turn these checks off for an assembly, type, method or property, so don't expect them everywhere.
- A virtual call loads `obj->klass`, then a code pointer and `MethodInfo*` at a fixed [vtable offset](#where-the-vtable-is). The slot number identifies the method. This layout applies from Unity 5.5 on. Earlier versions have a `vtable` pointer in the class. From 5.3.6 to 5.4.6 it leads to an array of the same pairs, and through 5.3.5 to an array of `MethodInfo*` only. The metadata contains each class's vtable, so you can identify the target without running the game if you know the object's class or the method can't be overridden. Otherwise you get the possible targets, one for each class that fits. Generic instances also need the generic method table, and generic virtual methods are looked up at runtime.
- An interface call first searches the class's interfaces for [the slot where its methods start](#where-the-vtable-is).
- Shared generic code handles many types. The `MethodInfo*` or, for an instance method of a generic class, the object's class tells it which ones at runtime.
- One function can also serve value types (full generic sharing). Unity [announced this for 2022.1](https://unity.com/blog/engine-platform/il2cpp-full-generic-sharing-in-unity-2022-1-beta), and the runtime has had a flag for it, `has_full_generic_sharing_signature` in `MethodInfo`, since 2021.2.0. An argument whose type is a generic parameter is then passed by pointer if it's a value type, and such a return value is written through an extra pointer parameter.

### Finding init and throw

The DLL doesn't name the functions that methods call for initialization and exceptions. Generated code calls each of them in a fixed way, so search the code for the instructions below and take the most common target. These are the x86-64 forms that MSVC produces.

| Function | Instructions around the call |
| --- | --- |
| Class initialization | `cmp dword ptr [class + cctor_finished], 0`, `jne`, sometimes a `mov`, then the call |
| Usage slot initialization, from 27 on | `lea rcx, [slot]`, then the call. You need the addresses of the slots first |
| The same, 19 to 24.5 | `mov ecx, [number]`, the call, then `mov byte ptr [flag], 1`. The number is a row of `metadataUsageLists` |
| Throw for a null reference | `test r, r` and `je` to the call, sometimes with `xor ecx, ecx` first. `int3` follows the call |
| Throw for an array index | `cmp index, [array + 24]` and `jae` to the call |
| Throw for a `throw` statement | The call, then `int3`. Its target calls the same function as the export `il2cpp_raise_exception`. Every target that does counts |

- Follow a target that is only a `jmp`. The address in the call can be such a jump.
- `il2cpp_runtime_class_init` is an export, so you can confirm class initialization with it.
- To confirm a throw, follow its calls to the name of the exception. The null one leads to the string `NullReferenceException` and the index one to `IndexOutOfRangeException`.
- A game can be built without null and bounds checks. Then there are few or no matches, and a handful can be chance.
- Through Unity 2021.1 the function you find for an array index only creates the exception. The next call throws it, so no `int3` follows the first.
- From 27 on there can be a second, less common function for usage slots.
- Two released games had two common functions for `throw`. In 5.3.0 to 5.3.2 each source file has its own copy of the function for `throw`, so there are many targets.

[`reader.py`](README.md#try-it) does this with `--helpers`.

### Where the vtable is

From Unity 5.5 on the vtable is at the end of `Il2CppClass`. On 64-bit each entry takes 16 bytes, with the code pointer first and the `MethodInfo*` 8 bytes later. For a virtual method with slot `s` the entry is at `klass + vtable + 16 * s`. `slot` in `methods` has the number, and `0xFFFF` means the method has no slot.

| Unity | Offset of `vtable` on 64-bit |
| --- | --- |
| 5.5 | 264 |
| 5.6 to 2017.4 | 272 |
| 2018.1 | 296 |
| 2018.2 | 304 |
| 2018.3 to 2018.4 | 296 |
| 2019.1 to 2020.1 | 304 |
| 2020.2 to 6000.6.0a7 | 312 |
| 6000.6.0b1 to 6000.7.0 | 304 |

In 2022.3, for example, a call through `[klass + 0x1A8]` uses slot 7, as `0x1A8` is 312 + 16 * 7.

The `slot` of an interface's method counts from the interface's first slot, which depends on the class. The class's rows in `interfaceOffsets` give that slot as `offset`, so the entry is at `klass + vtable + 16 * (offset + s)`.

To find the target in the metadata, read row `vtableStart + slot` of `vtableMethods` for the object's class.

## What is not there

Local names, comments, expression order and the original choice among equivalent expressions are lost. Unity usually strips code it finds unused before the conversion, unless the developer told it to keep that code. A game may also encrypt its metadata, pack its binary or load more code at runtime.
