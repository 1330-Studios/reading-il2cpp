# Layouts

[IL2CPP.md](IL2CPP.md) explains what the parts mean.
`layouts.json` has the same data, one full list for each layout, plus the structs in memory. A field of fixed width has `bytes`, and an `offset` if every field in the row is fixed. A field of variable width has `widthBy` instead, which names an index in the list below, and its table has no `rowBytes`. In a struct, `bytes` is the size by the C layout rule, and `sizeFromCompiler` says whether the compiler gave it too.
Sizes and offsets are decimal bytes.

## The 30 layouts

| Layout | Stored version | Unity | Header | Bytes for each table | Tables |
| --- | --- | --- | --- | --- | --- |
| 16 | 16 | 5.3.0 to 5.3.1 | 192 | 8 | 23 |
| 19 | 19 | 5.3.2 | 216 | 8 | 26 |
| 20 | 20 | 5.3.3 to 5.3.4 | 224 | 8 | 27 |
| 21 | 21 | 5.3.5 to 5.4.6 | 240 | 8 | 29 |
| 22 | 22 | 5.5 | 256 | 8 | 31 |
| 23 | 23 | 5.6 | 264 | 8 | 32 |
| 24.0 | 24 | 2017.1 to 2018.2 | 272 | 8 | 33 |
| 24.1 | 24 | 2018.3.0 to 2018.4.33 | 272 | 8 | 33 |
| 24.1b | 24 | 2018.4.34 to 2018.4.36 | 272 | 8 | 33 |
| 24.2 | 24 | 2019.1.0 to 2019.3.6 | 264 | 8 | 32 |
| 24.3 | 24 | 2019.3.7 to 2019.4.14, 2020.1.0 to 2020.1.10 | 264 | 8 | 32 |
| 24.4 | 24 | 2019.4.15 to 2019.4.20, 2020.1.11 to 2020.1.18 | 264 | 8 | 32 |
| 24.5 | 24 | 2019.4.21 to 2019.4.41 | 264 | 8 | 32 |
| 27.0 | 27 | 2020.2.0 to 2020.2.3 | 256 | 8 | 31 |
| 27.1 | 27 | 2020.2.4 to 2020.3 | 256 | 8 | 31 |
| 27.2 | 27 | 2021.1 | 256 | 8 | 31 |
| 29.0 | 29 | 2021.2.0 to 2021.3.39, 2022.1.0 before b7 | 256 | 8 | 31 |
| 29.1 | 29 | 2022.1.0b7 to 2022.3.32, 2023, 6000.0.0 to 6000.0.9 | 256 | 8 | 31 |
| 31.0 | 31 | 2021.3.40 and later 2021.3 | 256 | 8 | 31 |
| 31.1 | 31 | 2022.3.33 and later 2022.3, 6000.0.10 and later 6000.0, 6000.1, 6000.2 | 256 | 8 | 31 |
| 35 | 35 | 6000.3.0a2 to 6000.3.0a3 | 256 | 8 | 31 |
| 38 | 38 | 6000.3.0a5 | 380 | 12 | 31 |
| 39 | 39 | 6000.3.0b1 and later 6000.3, 6000.4, 6000.5.0a1 to 6000.5.0a2 | 380 | 12 | 31 |
| 104 | 104 | 6000.5.0a3 to 6000.5.0a4 | 392 | 12 | 32 |
| 105 | 105 | 6000.5.0a5 | 392 | 12 | 32 |
| 106 | 106 or 107 | 6000.5.0a6 and later 6000.5, 6000.6.0 through a5 | 392 | 12 | 32 |
| 106.1 | 106 or 107 | 6000.6.0a6 to 6000.6.0a7 | 392 | 12 | 32 |
| 108 | 108 | 6000.6.0b1 and later 6000.6, 6000.7.0a1 to 6000.7.0a2 | 500 | 12 | 41 |
| 110 | 110 | 6000.7.0a3 to 6000.7.0a5 | 524 | 12 | 43 |
| 112 | 112 | 6000.7.0 to 6000.7.1 | 548 | 12 | 45 |

The Unity versions come from files made by the converters of 72 editors and from the source of Unity's runtime, which [this archive](https://github.com/js6pak/libil2cpp-archive) has for most builds. The ranges are for final releases, unless they name an alpha or beta.

### Builds that aren't covered

Some version numbers were only used in patch, alpha and beta builds. They aren't described here, and `reader.py` rejects them.

| Stored version | Unity |
| --- | --- |
| 18 | 5.3.1p1 to 5.3.1p2 |
| 25 | 2020.2.0a8 to 2020.2.0a12 |
| 26 | 2020.2.0a13 |
| 28 | 2021.2.0b7 |
| 111 | 6000.7.0a6 to 6000.7.0b11, 7000.0.0a7 to 7000.0.0a20 |
| 113 | 7000.0.0b1 to 7000.0.0b2 |

Patch builds of 5.3 can be ahead of the table above. 5.3.1p3 and 5.3.1p4 store version 19, 5.3.2p1 to 5.3.2p4 store 20, and 5.3.4p2 to 5.3.4p6 store 21. Other alpha and beta builds can have a version number from the table with another layout. Unity 5.2.1p3 to 5.2.5 store version 16 too, but weren't checked.

## Tables

The header lists the tables in the order below and leaves out those a layout doesn't have. The fields of a row are in the order shown, with nothing between them.

From 38 on, some indices take 1, 2 or 4 bytes depending on a row count:

| Index | Narrow from | Count |
| --- | --- | --- |
| `type` | 38 | `typesCount` in the binary |
| `typedef` | 38 | rows of `typeDefinitions` |
| `container` | 38 | rows of `genericContainers` |
| `param` | 39 | rows of `parameters` |
| `iface` | 104 | rows of `interfaceOffsets` |
| `event` | 104 | rows of `events` |
| `property` | 104 | rows of `properties` |
| `nested` | 104 | rows of `nestedTypes` |
| `method` | 105 | rows of `methods` |
| `gparam` | 106 | rows of `genericParameters` |
| `field` | 106 | rows of `fields` |
| `defdata` | 106 | the count the header gives for `fieldAndParameterDefaultValueData` |
| `ginst` | 108 | `genericInstsCount` in the binary |
| `spec` | 108 | rows of `methodSpecsOnGenericType`, `genericMethodSpecsOnType` and `methodSpecs` together |
| `gcode` | 108 | `genericMethodPointersCount` in the binary |
| `invoker` | 108 | `invokerPointersCount` in the binary |
| `adjustor` | 108 | rows of `genericMethodFunctionsDefinitionsWithAdjustor` |

### stringLiterals

Layouts 16 to 112. Rows are `Il2CppStringLiteral`.

| Layouts | Bytes in a row |
| --- | --- |
| 16 to 31.1 | 8 |
| 35 to 112 | 4 |

| Field | Bytes | Layouts | Refers to |
| --- | --- | --- | --- |
| `length` | 4 | 16 to 31.1 | |
| `dataIndex` | 4 | 16 to 112 | offset in stringLiteralData |

### stringLiteralData

Layouts 16 to 112. Bytes.

### strings

Layouts 16 to 112. Bytes.

### events

Layouts 16 to 112. Rows are `Il2CppEventDefinition`.

| Layouts | Bytes in a row |
| --- | --- |
| 16 | 24 |
| 19 to 24.0 | 28 |
| 24.1 to 35 | 24 |
| 38 to 104 | 20 + type |
| 105 to 108 | 8 + type + 3 × method |
| 110 to 112 | 4 + type + 3 × method |

| Field | Bytes | Layouts | Refers to |
| --- | --- | --- | --- |
| `nameIndex` | 4 | 16 to 112 | offset in strings |
| `typeIndex` | 4, from 38 on 1, 2 or 4 by `type` | 16 to 112 | entry of types, in the binary |
| `add` | 4, from 105 on 1, 2 or 4 by `method` | 16 to 112 | counts from the first method of the type |
| `remove` | 4, from 105 on 1, 2 or 4 by `method` | 16 to 112 | counts from the first method of the type |
| `raise` | 4, from 105 on 1, 2 or 4 by `method` | 16 to 112 | counts from the first method of the type |
| `customAttributeIndex` | 4 | 16 to 24.0 | |
| `token` | 4 | 19 to 108 | |

### properties

Layouts 16 to 112. Rows are `Il2CppPropertyDefinition`.

| Layouts | Bytes in a row |
| --- | --- |
| 16 | 20 |
| 19 to 24.0 | 24 |
| 24.1 to 104 | 20 |
| 105 to 108 | 12 + 2 × method |
| 110 to 112 | 8 + 2 × method |

| Field | Bytes | Layouts | Refers to |
| --- | --- | --- | --- |
| `nameIndex` | 4 | 16 to 112 | offset in strings |
| `get` | 4, from 105 on 1, 2 or 4 by `method` | 16 to 112 | counts from the first method of the type |
| `set` | 4, from 105 on 1, 2 or 4 by `method` | 16 to 112 | counts from the first method of the type |
| `attrs` | 4 | 16 to 112 | |
| `customAttributeIndex` | 4 | 16 to 24.0 | |
| `token` | 4 | 19 to 108 | |

### methodSigs

Layouts 112. Bytes.

### methods

Layouts 16 to 112. Rows are `Il2CppMethodDefinition`.

| Layouts | Bytes in a row |
| --- | --- |
| 16 to 24.0 | 56 |
| 24.1 to 24.1b | 52 |
| 24.2 to 29.1 | 32 |
| 31.0 to 35 | 36 |
| 38 | 24 + typedef + type + container |
| 39 to 108 | 20 + typedef + type + param + container |
| 110 | 16 + typedef + type + param + container |
| 112 | 14 + typedef + param + container |

| Field | Bytes | Layouts | Refers to |
| --- | --- | --- | --- |
| `nameIndex` | 4 | 16 to 112 | offset in strings |
| `declaringType` | 4, from 38 on 1, 2 or 4 by `typedef` | 16 to 112 | row of typeDefinitions |
| `returnType` | 4, from 38 on 1, 2 or 4 by `type` | 16 to 110 | entry of types, in the binary |
| `returnParameterToken` | 4 | 31.0 to 110 | |
| `parameterStart` | 4, from 39 on 1, 2 or 4 by `param` | 16 to 112 | 16 to 110: first of parameterCount in parameters; 112: first of the parameters in parameters |
| `customAttributeIndex` | 4 | 16 to 24.0 | |
| `genericContainerIndex` | 4, from 38 on 1, 2 or 4 by `container` | 16 to 112 | row of genericContainers |
| `methodIndex` | 4 | 16 to 24.1b | entry of methodPointers, in the binary |
| `invokerIndex` | 4 | 16 to 24.1b | entry of invokerPointers, in the binary |
| `delegateWrapperIndex` | 4 | 16 to 24.1b | |
| `rgctxStartIndex` | 4 | 16 to 24.1b | first of rgctxCount in rgctxEntries |
| `rgctxCount` | 4 | 16 to 24.1b | |
| `token` | 4 | 16 to 108 | |
| `flags` | 2 | 16 to 112 | [bits](IL2CPP.md#bits-in-the-flags) |
| `iflags` | 2 | 16 to 112 | [bits](IL2CPP.md#bits-in-the-flags) |
| `slot` | 2 | 16 to 112 | |
| `parameterCount` | 2 | 16 to 110 | |
| `methodSigOffset` | 4 | 112 | offset in methodSigs |

### parameterDefaultValues

Layouts 16 to 112. Rows are `Il2CppParameterDefaultValue`.

| Layouts | Bytes in a row |
| --- | --- |
| 16 to 35 | 12 |
| 38 | 8 + type |
| 39 to 105 | 4 + param + type |
| 106 to 112 | param + type + defdata |

| Field | Bytes | Layouts | Refers to |
| --- | --- | --- | --- |
| `parameterIndex` | 4, from 39 on 1, 2 or 4 by `param` | 16 to 112 | row of parameters |
| `typeIndex` | 4, from 38 on 1, 2 or 4 by `type` | 16 to 112 | entry of types, in the binary |
| `dataIndex` | 4, from 106 on 1, 2 or 4 by `defdata` | 16 to 112 | offset in fieldAndParameterDefaultValueData |

### fieldDefaultValues

Layouts 16 to 112. Rows are `Il2CppFieldDefaultValue`.

| Layouts | Bytes in a row |
| --- | --- |
| 16 to 35 | 12 |
| 38 to 105 | 8 + type |
| 106 to 112 | field + type + defdata |

| Field | Bytes | Layouts | Refers to |
| --- | --- | --- | --- |
| `fieldIndex` | 4, from 106 on 1, 2 or 4 by `field` | 16 to 112 | row of fields |
| `typeIndex` | 4, from 38 on 1, 2 or 4 by `type` | 16 to 112 | entry of types, in the binary |
| `dataIndex` | 4, from 106 on 1, 2 or 4 by `defdata` | 16 to 112 | offset in fieldAndParameterDefaultValueData |

### fieldAndParameterDefaultValueData

Layouts 16 to 112. Bytes.

### fieldMarshaledSizes

Layouts 16 to 112. Rows are `Il2CppFieldMarshaledSize`.

| Layouts | Bytes in a row |
| --- | --- |
| 16 to 35 | 12 |
| 38 to 105 | 8 + type |
| 106 to 112 | 4 + field + type |

| Field | Bytes | Layouts | Refers to |
| --- | --- | --- | --- |
| `fieldIndex` | 4, from 106 on 1, 2 or 4 by `field` | 16 to 112 | row of fields |
| `typeIndex` | 4, from 38 on 1, 2 or 4 by `type` | 16 to 112 | entry of types, in the binary |
| `size` | 4 | 16 to 112 | |

### parameters

Layouts 16 to 112. Rows are `Il2CppParameterDefinition`.

| Layouts | Bytes in a row |
| --- | --- |
| 16 to 24.0 | 16 |
| 24.1 to 35 | 12 |
| 38 to 110 | 8 + type |
| 112 | 4 |

| Field | Bytes | Layouts | Refers to |
| --- | --- | --- | --- |
| `nameIndex` | 4 | 16 to 112 | offset in strings |
| `token` | 4 | 16 to 110 | |
| `customAttributeIndex` | 4 | 16 to 24.0 | |
| `typeIndex` | 4, from 38 on 1, 2 or 4 by `type` | 16 to 110 | entry of types, in the binary |

### fields

Layouts 16 to 112. Rows are `Il2CppFieldDefinition`.

| Layouts | Bytes in a row |
| --- | --- |
| 16 | 12 |
| 19 to 24.0 | 16 |
| 24.1 to 35 | 12 |
| 38 to 108 | 8 + type |
| 110 to 112 | 4 + type |

| Field | Bytes | Layouts | Refers to |
| --- | --- | --- | --- |
| `nameIndex` | 4 | 16 to 112 | offset in strings |
| `typeIndex` | 4, from 38 on 1, 2 or 4 by `type` | 16 to 112 | entry of types, in the binary |
| `customAttributeIndex` | 4 | 16 to 24.0 | |
| `token` | 4 | 19 to 108 | |

### genericParameters

Layouts 16 to 112. Rows are `Il2CppGenericParameter`.

| Layouts | Bytes in a row |
| --- | --- |
| 16 to 35 | 16 |
| 38 to 112 | 12 + container |

| Field | Bytes | Layouts | Refers to |
| --- | --- | --- | --- |
| `ownerIndex` | 4, from 38 on 1, 2 or 4 by `container` | 16 to 112 | row of genericContainers |
| `nameIndex` | 4 | 16 to 112 | offset in strings |
| `constraintsStart` | 2 | 16 to 112 | first of constraintsCount in genericParameterConstraints |
| `constraintsCount` | 2 | 16 to 112 | |
| `num` | 2 | 16 to 112 | |
| `flags` | 2 | 16 to 112 | [bits](IL2CPP.md#bits-in-the-flags) |

### genericParameterConstraints

Layouts 16 to 112. One number per row.

| Layouts | Bytes in a row |
| --- | --- |
| 16 to 35 | 4 |
| 38 to 112 | type |

| Field | Bytes | Layouts | Refers to |
| --- | --- | --- | --- |
| (unnamed) | 4, from 38 on 1, 2 or 4 by `type` | 16 to 112 | entry of types, in the binary |

### genericContainers

Layouts 16 to 112. Rows are `Il2CppGenericContainer`.

| Layouts | Bytes in a row |
| --- | --- |
| 16 to 105 | 16 |
| 106 to 112 | 7 + gparam |

| Field | Bytes | Layouts | Refers to |
| --- | --- | --- | --- |
| `ownerIndex` | 4 | 16 to 112 | row of typeDefinitions, or of methods if is_method |
| `type_argc` | 4 | 16 to 105 | |
| `is_method` | 4 | 16 to 105 | |
| `type_argc` | 2 | 106 to 112 | |
| `is_method` | 1 | 106 to 112 | |
| `genericParameterStart` | 4, from 106 on 1, 2 or 4 by `gparam` | 16 to 112 | first of type_argc in genericParameters |

### nestedTypes

Layouts 16 to 112. One number per row.

| Layouts | Bytes in a row |
| --- | --- |
| 16 to 112 | 4 |

| Field | Bytes | Layouts | Refers to |
| --- | --- | --- | --- |
| (unnamed) | 4 | 16 to 112 | row of typeDefinitions |

### interfaces

Layouts 16 to 112. One number per row.

| Layouts | Bytes in a row |
| --- | --- |
| 16 to 35 | 4 |
| 38 to 112 | type |

| Field | Bytes | Layouts | Refers to |
| --- | --- | --- | --- |
| (unnamed) | 4, from 38 on 1, 2 or 4 by `type` | 16 to 112 | entry of types, in the binary |

### vtableMethods

Layouts 16 to 112. One number per row.

| Layouts | Bytes in a row |
| --- | --- |
| 16 to 112 | 4 |

| Field | Bytes | Layouts | Refers to |
| --- | --- | --- | --- |
| (unnamed) | 4 | 16 to 112 | 16: entry of methodReferences in bits 0 to 30, or 0; 19 to 112: usage value of a method, or a special value |

### interfaceOffsets

Layouts 16 to 112. Rows are `Il2CppInterfaceOffsetPair`.

| Layouts | Bytes in a row |
| --- | --- |
| 16 to 35 | 8 |
| 38 to 112 | 4 + type |

| Field | Bytes | Layouts | Refers to |
| --- | --- | --- | --- |
| `interfaceTypeIndex` | 4, from 38 on 1, 2 or 4 by `type` | 16 to 112 | entry of types, in the binary |
| `offset` | 4 | 16 to 112 | |

### typeDefinitions

Layouts 16 to 112. Rows are `Il2CppTypeDefinition`.

| Layouts | Bytes in a row |
| --- | --- |
| 16 | 108 |
| 19 to 20 | 112 |
| 21 to 22 | 120 |
| 23 to 24.0 | 104 |
| 24.1 to 24.1b | 100 |
| 24.2 to 24.5 | 92 |
| 27.0 to 31.1 | 88 |
| 35 | 84 |
| 38 to 39 | 68 + 3 × type + container |
| 104 | 48 + 3 × type + container + event + property + nested + 2 × iface |
| 105 | 44 + 3 × type + container + method + event + property + nested + 2 × iface |
| 106 to 108 | 40 + 3 × type + container + field + method + event + property + nested + 2 × iface |
| 110 to 112 | 36 + 3 × type + container + field + method + event + property + nested + 2 × iface |

| Field | Bytes | Layouts | Refers to |
| --- | --- | --- | --- |
| `nameIndex` | 4 | 16 to 112 | offset in strings |
| `namespaceIndex` | 4 | 16 to 112 | offset in strings |
| `customAttributeIndex` | 4 | 16 to 24.0 | |
| `byvalTypeIndex` | 4, from 38 on 1, 2 or 4 by `type` | 16 to 112 | entry of types, in the binary |
| `byrefTypeIndex` | 4 | 16 to 24.5 | entry of types, in the binary |
| `declaringTypeIndex` | 4, from 38 on 1, 2 or 4 by `type` | 16 to 112 | entry of types, in the binary |
| `parentIndex` | 4, from 38 on 1, 2 or 4 by `type` | 16 to 112 | entry of types, in the binary |
| `elementTypeIndex` | 4 | 16 to 31.1 | entry of types, in the binary |
| `rgctxStartIndex` | 4 | 16 to 24.1b | first of rgctxCount in rgctxEntries |
| `rgctxCount` | 4 | 16 to 24.1b | |
| `genericContainerIndex` | 4, from 38 on 1, 2 or 4 by `container` | 16 to 112 | row of genericContainers |
| `delegateWrapperFromManagedToNativeIndex` | 4 | 16 to 22 | |
| `marshalingFunctionsIndex` | 4 | 16 to 22 | |
| `ccwFunctionIndex` | 4 | 21 to 22 | |
| `guidIndex` | 4 | 21 to 22 | |
| `flags` | 4 | 16 to 112 | [bits](IL2CPP.md#bits-in-the-flags) |
| `fieldStart` | 4, from 106 on 1, 2 or 4 by `field` | 16 to 112 | first of field_count in fields |
| `methodStart` | 4, from 105 on 1, 2 or 4 by `method` | 16 to 112 | 16 to 108: first of method_count in methods; 110 to 112: first of the ordinary methods in methods |
| `eventStart` | 4, from 104 on 1, 2 or 4 by `event` | 16 to 112 | first of event_count in events |
| `propertyStart` | 4, from 104 on 1, 2 or 4 by `property` | 16 to 112 | first of property_count in properties |
| `nestedTypesStart` | 4, from 104 on 1, 2 or 4 by `nested` | 16 to 112 | first of nested_type_count in nestedTypes |
| `interfacesStart` | 4, from 104 on 1, 2 or 4 by `iface` | 16 to 112 | first of interfaces_count in interfaces |
| `vtableStart` | 4 | 16 to 112 | first of vtable_count in vtableMethods |
| `interfaceOffsetsStart` | 4, from 104 on 1, 2 or 4 by `iface` | 16 to 112 | first of interface_offsets_count in interfaceOffsets |
| `method_count` | 2 | 16 to 112 | |
| `property_count` | 2 | 16 to 112 | |
| `field_count` | 2 | 16 to 112 | |
| `event_count` | 2 | 16 to 112 | |
| `nested_type_count` | 2 | 16 to 112 | |
| `vtable_count` | 2 | 16 to 112 | |
| `interfaces_count` | 2 | 16 to 112 | |
| `interface_offsets_count` | 2 | 16 to 112 | |
| `bitfield` | 4 | 16 to 112 | [bits](IL2CPP.md#bits-in-the-flags) |
| `token` | 4 | 19 to 108 | |

### typeInlineArrays

Layouts 104 to 112. Rows are `Il2CppTypeIndexAndLength`.

| Layouts | Bytes in a row |
| --- | --- |
| 104 to 112 | 4 + type |

| Field | Bytes | Layouts | Refers to |
| --- | --- | --- | --- |
| `typeIndex` | 1, 2 or 4 by `type` | 104 to 112 | row of typeDefinitions |
| `length` | 4 | 104 to 112 | |

### typeExplicitSizes

Layouts 112. Rows are `Il2CppTypeIndexAndLength`.

| Layouts | Bytes in a row |
| --- | --- |
| 112 | 4 + type |

| Field | Bytes | Layouts | Refers to |
| --- | --- | --- | --- |
| `typeIndex` | 1, 2 or 4 by `type` | 112 | row of typeDefinitions |
| `length` | 4 | 112 | |

### rgctxEntries

Layouts 16 to 24.1b. Rows are `Il2CppRGCTXDefinition`.

| Layouts | Bytes in a row |
| --- | --- |
| 16 to 24.1b | 8 |

| Field | Bytes | Layouts | Refers to |
| --- | --- | --- | --- |
| `type` | 4 | 16 to 24.1b | |
| `data` | 4 | 16 to 24.1b | |

### images

Layouts 16 to 112. Rows are `Il2CppImageDefinition`.

| Layouts | Bytes in a row |
| --- | --- |
| 16 | 20 |
| 19 to 23 | 24 |
| 24.0 | 32 |
| 24.1 to 35 | 40 |
| 38 to 104 | 32 + 2 × typedef |
| 105 to 106.1 | 28 + 2 × typedef + method |
| 108 | 44 + 3 × typedef + method |
| 110 to 112 | 56 + 3 × typedef + 2 × method |

| Field | Bytes | Layouts | Refers to |
| --- | --- | --- | --- |
| `nameIndex` | 4 | 16 to 112 | offset in strings |
| `assemblyIndex` | 4 | 16 to 112 | row of assemblies |
| `typeStart` | 4, from 38 on 1, 2 or 4 by `typedef` | 16 to 112 | first of typeCount in typeDefinitions |
| `typeCount` | 4 | 16 to 112 | |
| `exportedTypeStart` | 4, from 38 on 1, 2 or 4 by `typedef` | 24.0 to 112 | first of exportedTypeCount in exportedTypeDefinitions |
| `exportedTypeCount` | 4 | 24.0 to 112 | |
| `entryPointIndex` | 4, from 105 on 1, 2 or 4 by `method` | 16 to 112 | row of methods |
| `token` | 4 | 19 to 112 | |
| `customAttributeStart` | 4 | 24.1 to 112 | 24.1 to 27.2: first of customAttributeCount in attributesInfo; 29.0 to 112: first of customAttributeCount in attributeDataRanges |
| `customAttributeCount` | 4 | 24.1 to 112 | |
| `invokerIndicesStart` | 4 | 108 to 112 | first of one row per method in invokerIndices |
| `rgctxRangesStart` | 4 | 108 to 112 | first of rgctxRangesCount in rgctxRanges |
| `rgctxRangesCount` | 4 | 108 to 112 | |
| `staticConstructorStart` | 1, 2 or 4 by `typedef` | 108 to 112 | first of staticConstructorCount in staticConstructorTypeIndices |
| `staticConstructorCount` | 4 | 108 to 112 | |
| `fieldStart` | 4 | 110 to 112 | |
| `propertyStart` | 4 | 110 to 112 | |
| `eventStart` | 4 | 110 to 112 | |
| `methodStart` | 1, 2 or 4 by `method` | 110 to 112 | |

### assemblies

Layouts 16 to 112. Rows are `Il2CppAssemblyDefinition`.

| Layouts | Bytes in a row |
| --- | --- |
| 16 to 19 | 60 |
| 20 to 24.1 | 68 |
| 24.1b | 64 |
| 24.2 to 24.3 | 68 |
| 24.4 to 35 | 64 |
| 38 to 112 | 68 |

| Field | Bytes | Layouts | Refers to |
| --- | --- | --- | --- |
| `imageIndex` | 4 | 16 to 112 | row of images |
| `token` | 4 | 24.1 to 112 | |
| `moduleToken` | 4 | 38 to 112 | |
| `customAttributeIndex` | 4 | 16 to 24.0 | |
| `referencedAssemblyStart` | 4 | 20 to 112 | first of referencedAssemblyCount in referencedAssemblies |
| `referencedAssemblyCount` | 4 | 20 to 112 | |
| `aname.nameIndex` | 4 | 16 to 112 | offset in strings |
| `aname.cultureIndex` | 4 | 16 to 112 | offset in strings |
| `aname.hashValueIndex` | 4 | 16 to 24.1, 24.2 to 24.3 | |
| `aname.publicKeyIndex` | 4 | 16 to 112 | offset in strings |
| `aname.hash_alg` | 4 | 16 to 112 | |
| `aname.hash_len` | 4 | 16 to 112 | |
| `aname.flags` | 4 | 16 to 112 | |
| `aname.major` | 4 | 16 to 112 | |
| `aname.minor` | 4 | 16 to 112 | |
| `aname.build` | 4 | 16 to 112 | |
| `aname.revision` | 4 | 16 to 112 | |
| `aname.public_key_token` | 8 | 16 to 112 | |

### metadataUsageLists

Layouts 19 to 24.5. Rows are `Il2CppMetadataUsageList`.

| Layouts | Bytes in a row |
| --- | --- |
| 19 to 24.5 | 8 |

| Field | Bytes | Layouts | Refers to |
| --- | --- | --- | --- |
| `start` | 4 | 19 to 24.5 | first of count in metadataUsagePairs |
| `count` | 4 | 19 to 24.5 | |

### metadataUsagePairs

Layouts 19 to 24.5. Rows are `Il2CppMetadataUsagePair`.

| Layouts | Bytes in a row |
| --- | --- |
| 19 to 24.5 | 8 |

| Field | Bytes | Layouts | Refers to |
| --- | --- | --- | --- |
| `destinationIndex` | 4 | 19 to 24.5 | |
| `encodedSourceIndex` | 4 | 19 to 24.5 | |

### fieldRefs

Layouts 19 to 112. Rows are `Il2CppFieldRef`.

| Layouts | Bytes in a row |
| --- | --- |
| 19 to 35 | 8 |
| 38 to 105 | 4 + type |
| 106 to 112 | type + field |

| Field | Bytes | Layouts | Refers to |
| --- | --- | --- | --- |
| `typeIndex` | 4, from 38 on 1, 2 or 4 by `type` | 19 to 112 | entry of types, in the binary |
| `fieldIndex` | 4, from 106 on 1, 2 or 4 by `field` | 19 to 112 | counts from the first field of the type |

### referencedAssemblies

Layouts 20 to 112. One number per row.

| Layouts | Bytes in a row |
| --- | --- |
| 20 to 112 | 4 |

| Field | Bytes | Layouts | Refers to |
| --- | --- | --- | --- |
| (unnamed) | 4 | 20 to 112 | row of assemblies |

### attributesInfo

Layouts 21 to 27.2. Rows are `Il2CppCustomAttributeTypeRange`.

| Layouts | Bytes in a row |
| --- | --- |
| 21 to 24.0 | 8 |
| 24.1 to 27.2 | 12 |

| Field | Bytes | Layouts | Refers to |
| --- | --- | --- | --- |
| `token` | 4 | 24.1 to 27.2 | |
| `start` | 4 | 21 to 27.2 | first of count in attributeTypes |
| `count` | 4 | 21 to 27.2 | |

### attributeTypes

Layouts 21 to 27.2. One number per row.

| Layouts | Bytes in a row |
| --- | --- |
| 21 to 27.2 | 4 |

| Field | Bytes | Layouts | Refers to |
| --- | --- | --- | --- |
| (unnamed) | 4 | 21 to 27.2 | entry of types, in the binary |

### attributeData

Layouts 29.0 to 112. Bytes.

### attributeDataRanges

Layouts 29.0 to 112. Rows are `Il2CppCustomAttributeDataRange`.

| Layouts | Bytes in a row |
| --- | --- |
| 29.0 to 112 | 8 |

| Field | Bytes | Layouts | Refers to |
| --- | --- | --- | --- |
| `token` | 4 | 29.0 to 112 | |
| `startOffset` | 4 | 29.0 to 112 | offset in attributeData |

### unresolvedIndirectCallParameterTypes

Layouts 22 to 112. One number per row.

| Layouts | Bytes in a row |
| --- | --- |
| 22 to 35 | 4 |
| 38 to 112 | type |

| Field | Bytes | Layouts | Refers to |
| --- | --- | --- | --- |
| (unnamed) | 4, from 38 on 1, 2 or 4 by `type` | 22 to 112 | entry of types, in the binary |

### unresolvedIndirectCallParameterRanges

Layouts 22 to 112. Rows are `Il2CppMetadataRange`.

| Layouts | Bytes in a row |
| --- | --- |
| 22 to 112 | 8 |

| Field | Bytes | Layouts | Refers to |
| --- | --- | --- | --- |
| `start` | 4 | 22 to 112 | first of length in unresolvedIndirectCallParameterTypes |
| `length` | 4 | 22 to 112 | |

### windowsRuntimeTypeNames

Layouts 23 to 112. Rows are `Il2CppWindowsRuntimeTypeNamePair`.

| Layouts | Bytes in a row |
| --- | --- |
| 23 to 35 | 8 |
| 38 to 112 | 4 + type |

| Field | Bytes | Layouts | Refers to |
| --- | --- | --- | --- |
| `nameIndex` | 4 | 23 to 112 | 23 to 24.5: offset in strings; 27.0 to 112: offset in windowsRuntimeStrings |
| `typeIndex` | 4, from 38 on 1, 2 or 4 by `type` | 23 to 112 | entry of types, in the binary |

### windowsRuntimeStrings

Layouts 27.0 to 112. Bytes.

### exportedTypeDefinitions

Layouts 24.0 to 112. One number per row.

| Layouts | Bytes in a row |
| --- | --- |
| 24.0 to 112 | 4 |

| Field | Bytes | Layouts | Refers to |
| --- | --- | --- | --- |
| (unnamed) | 4 | 24.0 to 112 | row of typeDefinitions |

### methodSpecsOnGenericType

Layouts 108 to 112. Rows are `Il2CppMethodSpecOnGenericType`.

| Layouts | Bytes in a row |
| --- | --- |
| 108 to 112 | method + ginst |

| Field | Bytes | Layouts | Refers to |
| --- | --- | --- | --- |
| `methodDefinitionIndex` | 1, 2 or 4 by `method` | 108 to 112 | row of methods |
| `classIndexIndex` | 1, 2 or 4 by `ginst` | 108 to 112 | entry of genericInsts, in the binary |

### genericMethodSpecsOnType

Layouts 108 to 112. Rows are `Il2CppGenericMethodSpecOnType`.

| Layouts | Bytes in a row |
| --- | --- |
| 108 to 112 | method + ginst |

| Field | Bytes | Layouts | Refers to |
| --- | --- | --- | --- |
| `methodDefinitionIndex` | 1, 2 or 4 by `method` | 108 to 112 | row of methods |
| `methodIndexIndex` | 1, 2 or 4 by `ginst` | 108 to 112 | entry of genericInsts, in the binary |

### methodSpecs

Layouts 108 to 112. Rows are `Il2CppMethodSpec`.

| Layouts | Bytes in a row |
| --- | --- |
| 108 to 112 | method + 2 × ginst |

| Field | Bytes | Layouts | Refers to |
| --- | --- | --- | --- |
| `methodDefinitionIndex` | 1, 2 or 4 by `method` | 108 to 112 | row of methods |
| `classIndexIndex` | 1, 2 or 4 by `ginst` | 108 to 112 | entry of genericInsts, in the binary |
| `methodIndexIndex` | 1, 2 or 4 by `ginst` | 108 to 112 | entry of genericInsts, in the binary |

### genericMethodFunctionsDefinitions

Layouts 108 to 112. Rows are `Il2CppGenericMethodFunctionsDefinitions`.

| Layouts | Bytes in a row |
| --- | --- |
| 108 to 112 | spec + gcode + invoker |

| Field | Bytes | Layouts | Refers to |
| --- | --- | --- | --- |
| `genericMethodIndex` | 1, 2 or 4 by `spec` | 108 to 112 | row of the three spec tables, counted together |
| `methodIndex` | 1, 2 or 4 by `gcode` | 108 to 112 | entry of genericMethodPointers, in the binary |
| `invokerIndex` | 1, 2 or 4 by `invoker` | 108 to 112 | entry of invokerPointers, in the binary |

### genericMethodFunctionsDefinitionsWithAdjustor

Layouts 108 to 112. Rows are `Il2CppGenericMethodFunctionsDefinitionsWithAdjustor`.

| Layouts | Bytes in a row |
| --- | --- |
| 108 to 112 | spec + gcode + invoker + adjustor |

| Field | Bytes | Layouts | Refers to |
| --- | --- | --- | --- |
| `genericMethodIndex` | 1, 2 or 4 by `spec` | 108 to 112 | row of the three spec tables, counted together |
| `methodIndex` | 1, 2 or 4 by `gcode` | 108 to 112 | entry of genericMethodPointers, in the binary |
| `invokerIndex` | 1, 2 or 4 by `invoker` | 108 to 112 | entry of invokerPointers, in the binary |
| `adjustorThunkIndex` | 1, 2 or 4 by `adjustor` | 108 to 112 | entry of genericAdjustorThunks, in the binary |

### invokerIndices

Layouts 108 to 112. One number per row.

| Layouts | Bytes in a row |
| --- | --- |
| 108 to 112 | invoker |

| Field | Bytes | Layouts | Refers to |
| --- | --- | --- | --- |
| (unnamed) | 1, 2 or 4 by `invoker` | 108 to 112 | entry of invokerPointers, in the binary |

### rgctxRanges

Layouts 108 to 112. Rows are `Il2CppTokenRangePair`.

| Layouts | Bytes in a row |
| --- | --- |
| 108 to 112 | 12 |

| Field | Bytes | Layouts | Refers to |
| --- | --- | --- | --- |
| `token` | 4 | 108 to 112 | |
| `start` | 4 | 108 to 112 | first of length in rgctxValues |
| `length` | 4 | 108 to 112 | |

### rgctxValues

Layouts 108 to 112. Rows are `Il2CppRGCTXDefinition`.

| Layouts | Bytes in a row |
| --- | --- |
| 108 to 112 | 5 |

| Field | Bytes | Layouts | Refers to |
| --- | --- | --- | --- |
| `type` | 1 | 108 to 112 | |
| `data` | 4 | 108 to 112 | |

### staticConstructorTypeIndices

Layouts 108 to 112. One number per row.

| Layouts | Bytes in a row |
| --- | --- |
| 108 to 112 | typedef |

| Field | Bytes | Layouts | Refers to |
| --- | --- | --- | --- |
| (unnamed) | 1, 2 or 4 by `typedef` | 108 to 112 | row of typeDefinitions |

### generatedMethodTypeInfos

Layouts 110 to 112. Rows are `Il2CppGeneratedMethodTypeInfo`.

| Layouts | Bytes in a row |
| --- | --- |
| 110 to 112 | 12 |

| Field | Bytes | Layouts | Refers to |
| --- | --- | --- | --- |
| `typeIndex` | 4 | 110 to 112 | row of typeDefinitions |
| `generatedMethodStart` | 4 | 110 to 112 | first of generatedMethodCount in methods |
| `generatedMethodCount` | 4 | 110 to 112 | |

### generatedMethodTokens

Layouts 110 to 112. One number per row.

| Layouts | Bytes in a row |
| --- | --- |
| 110 to 112 | 4 |

| Field | Bytes | Layouts | Refers to |
| --- | --- | --- | --- |
| (unnamed) | 4 | 110 to 112 | token of a method, one of the last rows of methods |

## Structs in the binary

Unity versions are the first and last whose headers gave these offsets. For structs from 2021.2 on, `layouts.json` has only the Linux targets. In all 86 older structs compiled for both, the 64-bit offsets are the same on Windows and Linux. Lines of releases overlap: 2020.1 came out alongside 2019.4, and 2021.3 alongside 2022. IL2CPP.md lists the [ranges for each line](IL2CPP.md#layout-of-the-two-structs).

### Il2CppCodeRegistration

**Unity 5.3.0 to 5.3.4**

Metadata layouts 16, 19, 20.

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `methodPointersCount` | 4 bytes | 0 | 0 |
| `methodPointers` | pointer | 8 | 4 |
| `delegateWrappersFromNativeToManagedCount` | 4 bytes | 16 | 8 |
| `delegateWrappersFromNativeToManaged` | pointer | 24 | 12 |
| `delegateWrappersFromManagedToNativeCount` | 4 bytes | 32 | 16 |
| `delegateWrappersFromManagedToNative` | pointer | 40 | 20 |
| `marshalingFunctionsCount` | 4 bytes | 48 | 24 |
| `marshalingFunctions` | pointer | 56 | 28 |
| `genericMethodPointersCount` | 4 bytes | 64 | 32 |
| `genericMethodPointers` | pointer | 72 | 36 |
| `invokerPointersCount` | 4 bytes | 80 | 40 |
| `invokerPointers` | pointer | 88 | 44 |
| `customAttributeCount` | 4 bytes | 96 | 48 |
| `customAttributeGenerators` | pointer | 104 | 52 |
| size | | 112 | 56 |

**Unity 5.3.5**

Metadata layouts 21.

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `methodPointersCount` | 4 bytes | 0 | 0 |
| `methodPointers` | pointer | 8 | 4 |
| `delegateWrappersFromNativeToManagedCount` | 4 bytes | 16 | 8 |
| `delegateWrappersFromNativeToManaged` | pointer | 24 | 12 |
| `delegateWrappersFromManagedToNativeCount` | 4 bytes | 32 | 16 |
| `delegateWrappersFromManagedToNative` | pointer | 40 | 20 |
| `marshalingFunctionsCount` | 4 bytes | 48 | 24 |
| `marshalingFunctions` | pointer | 56 | 28 |
| `ccwMarshalingFunctionsCount` | 4 bytes | 64 | 32 |
| `ccwMarshalingFunctions` | pointer | 72 | 36 |
| `genericMethodPointersCount` | 4 bytes | 80 | 40 |
| `genericMethodPointers` | pointer | 88 | 44 |
| `invokerPointersCount` | 4 bytes | 96 | 48 |
| `invokerPointers` | pointer | 104 | 52 |
| `customAttributeCount` | 4 bytes | 112 | 56 |
| `customAttributeGenerators` | pointer | 120 | 60 |
| `guidCount` | 4 bytes | 128 | 64 |
| `guids` | pointer | 136 | 68 |
| size | | 144 | 72 |

**Unity 5.3.6 to 5.4.6**

Metadata layouts 21.

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `methodPointersCount` | 4 bytes | 0 | 0 |
| `methodPointers` | pointer | 8 | 4 |
| `reversePInvokeWrapperCount` | 4 bytes | 16 | 8 |
| `reversePInvokeWrappers` | pointer | 24 | 12 |
| `delegateWrappersFromManagedToNativeCount` | 4 bytes | 32 | 16 |
| `delegateWrappersFromManagedToNative` | pointer | 40 | 20 |
| `marshalingFunctionsCount` | 4 bytes | 48 | 24 |
| `marshalingFunctions` | pointer | 56 | 28 |
| `ccwMarshalingFunctionsCount` | 4 bytes | 64 | 32 |
| `ccwMarshalingFunctions` | pointer | 72 | 36 |
| `genericMethodPointersCount` | 4 bytes | 80 | 40 |
| `genericMethodPointers` | pointer | 88 | 44 |
| `invokerPointersCount` | 4 bytes | 96 | 48 |
| `invokerPointers` | pointer | 104 | 52 |
| `customAttributeCount` | 4 bytes | 112 | 56 |
| `customAttributeGenerators` | pointer | 120 | 60 |
| `guidCount` | 4 bytes | 128 | 64 |
| `guids` | pointer | 136 | 68 |
| size | | 144 | 72 |

**Unity 5.5.0 to 5.5.6**

Metadata layouts 22.

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `methodPointersCount` | 4 bytes | 0 | 0 |
| `methodPointers` | pointer | 8 | 4 |
| `reversePInvokeWrapperCount` | 4 bytes | 16 | 8 |
| `reversePInvokeWrappers` | pointer | 24 | 12 |
| `delegateWrappersFromManagedToNativeCount` | 4 bytes | 32 | 16 |
| `delegateWrappersFromManagedToNative` | pointer | 40 | 20 |
| `marshalingFunctionsCount` | 4 bytes | 48 | 24 |
| `marshalingFunctions` | pointer | 56 | 28 |
| `ccwMarshalingFunctionsCount` | 4 bytes | 64 | 32 |
| `ccwMarshalingFunctions` | pointer | 72 | 36 |
| `genericMethodPointersCount` | 4 bytes | 80 | 40 |
| `genericMethodPointers` | pointer | 88 | 44 |
| `invokerPointersCount` | 4 bytes | 96 | 48 |
| `invokerPointers` | pointer | 104 | 52 |
| `customAttributeCount` | 4 bytes | 112 | 56 |
| `customAttributeGenerators` | pointer | 120 | 60 |
| `guidCount` | 4 bytes | 128 | 64 |
| `guids` | pointer | 136 | 68 |
| `unresolvedVirtualCallCount` | 4 bytes | 144 | 72 |
| `unresolvedVirtualCallPointers` | pointer | 152 | 76 |
| size | | 160 | 80 |

**Unity 5.6.0 to 2018.4.17**

Metadata layouts 23, 24.0, 24.1.

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `methodPointersCount` | 4 bytes | 0 | 0 |
| `methodPointers` | pointer | 8 | 4 |
| `reversePInvokeWrapperCount` | 4 bytes | 16 | 8 |
| `reversePInvokeWrappers` | pointer | 24 | 12 |
| `genericMethodPointersCount` | 4 bytes | 32 | 16 |
| `genericMethodPointers` | pointer | 40 | 20 |
| `invokerPointersCount` | 4 bytes | 48 | 24 |
| `invokerPointers` | pointer | 56 | 28 |
| `customAttributeCount` | 4 bytes | 64 | 32 |
| `customAttributeGenerators` | pointer | 72 | 36 |
| `unresolvedVirtualCallCount` | 4 bytes | 80 | 40 |
| `unresolvedVirtualCallPointers` | pointer | 88 | 44 |
| `interopDataCount` | 4 bytes | 96 | 48 |
| `interopData` | pointer | 104 | 52 |
| size | | 112 | 56 |

**Unity 2018.4.18 to 2018.4.36**

Metadata layouts 24.1, 24.1b.

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `methodPointersCount` | 4 bytes | 0 | 0 |
| `methodPointers` | pointer | 8 | 4 |
| `reversePInvokeWrapperCount` | 4 bytes | 16 | 8 |
| `reversePInvokeWrappers` | pointer | 24 | 12 |
| `genericMethodPointersCount` | 4 bytes | 32 | 16 |
| `genericMethodPointers` | pointer | 40 | 20 |
| `invokerPointersCount` | 4 bytes | 48 | 24 |
| `invokerPointers` | pointer | 56 | 28 |
| `customAttributeCount` | 4 bytes | 64 | 32 |
| `customAttributeGenerators` | pointer | 72 | 36 |
| `unresolvedVirtualCallCount` | 4 bytes | 80 | 40 |
| `unresolvedVirtualCallPointers` | pointer | 88 | 44 |
| `interopDataCount` | 4 bytes | 96 | 48 |
| `interopData` | pointer | 104 | 52 |
| `windowsRuntimeFactoryCount` | 4 bytes | 112 | 56 |
| `windowsRuntimeFactoryTable` | pointer | 120 | 60 |
| size | | 128 | 64 |

**Unity 2019.1.0 to 2019.3.6**

Metadata layouts 24.2.

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `reversePInvokeWrapperCount` | 4 bytes | 0 | 0 |
| `reversePInvokeWrappers` | pointer | 8 | 4 |
| `genericMethodPointersCount` | 4 bytes | 16 | 8 |
| `genericMethodPointers` | pointer | 24 | 12 |
| `invokerPointersCount` | 4 bytes | 32 | 16 |
| `invokerPointers` | pointer | 40 | 20 |
| `customAttributeCount` | 4 bytes | 48 | 24 |
| `customAttributeGenerators` | pointer | 56 | 28 |
| `unresolvedVirtualCallCount` | 4 bytes | 64 | 32 |
| `unresolvedVirtualCallPointers` | pointer | 72 | 36 |
| `interopDataCount` | 4 bytes | 80 | 40 |
| `interopData` | pointer | 88 | 44 |
| `codeGenModulesCount` | 4 bytes | 96 | 48 |
| `codeGenModules` | pointer | 104 | 52 |
| size | | 112 | 56 |

**Unity 2019.3.7 to 2020.1.17**

Metadata layouts 24.3, 24.4.

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `reversePInvokeWrapperCount` | 4 bytes | 0 | 0 |
| `reversePInvokeWrappers` | pointer | 8 | 4 |
| `genericMethodPointersCount` | 4 bytes | 16 | 8 |
| `genericMethodPointers` | pointer | 24 | 12 |
| `invokerPointersCount` | 4 bytes | 32 | 16 |
| `invokerPointers` | pointer | 40 | 20 |
| `customAttributeCount` | 4 bytes | 48 | 24 |
| `customAttributeGenerators` | pointer | 56 | 28 |
| `unresolvedVirtualCallCount` | 4 bytes | 64 | 32 |
| `unresolvedVirtualCallPointers` | pointer | 72 | 36 |
| `interopDataCount` | 4 bytes | 80 | 40 |
| `interopData` | pointer | 88 | 44 |
| `windowsRuntimeFactoryCount` | 4 bytes | 96 | 48 |
| `windowsRuntimeFactoryTable` | pointer | 104 | 52 |
| `codeGenModulesCount` | 4 bytes | 112 | 56 |
| `codeGenModules` | pointer | 120 | 60 |
| size | | 128 | 64 |

**Unity 2019.4.21 to 2019.4.40**

Metadata layouts 24.5.

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `reversePInvokeWrapperCount` | 4 bytes | 0 | 0 |
| `reversePInvokeWrappers` | pointer | 8 | 4 |
| `genericMethodPointersCount` | 4 bytes | 16 | 8 |
| `genericMethodPointers` | pointer | 24 | 12 |
| `genericAdjustorThunks` | pointer | 32 | 16 |
| `invokerPointersCount` | 4 bytes | 40 | 20 |
| `invokerPointers` | pointer | 48 | 24 |
| `customAttributeCount` | 4 bytes | 56 | 28 |
| `customAttributeGenerators` | pointer | 64 | 32 |
| `unresolvedVirtualCallCount` | 4 bytes | 72 | 36 |
| `unresolvedVirtualCallPointers` | pointer | 80 | 40 |
| `interopDataCount` | 4 bytes | 88 | 44 |
| `interopData` | pointer | 96 | 48 |
| `windowsRuntimeFactoryCount` | 4 bytes | 104 | 52 |
| `windowsRuntimeFactoryTable` | pointer | 112 | 56 |
| `codeGenModulesCount` | 4 bytes | 120 | 60 |
| `codeGenModules` | pointer | 128 | 64 |
| size | | 136 | 68 |

**Unity 2020.2.0 to 2020.2.3**

Metadata layouts 27.0.

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `reversePInvokeWrapperCount` | 4 bytes | 0 | 0 |
| `reversePInvokeWrappers` | pointer | 8 | 4 |
| `genericMethodPointersCount` | 4 bytes | 16 | 8 |
| `genericMethodPointers` | pointer | 24 | 12 |
| `invokerPointersCount` | 4 bytes | 32 | 16 |
| `invokerPointers` | pointer | 40 | 20 |
| `unresolvedVirtualCallCount` | 4 bytes | 48 | 24 |
| `unresolvedVirtualCallPointers` | pointer | 56 | 28 |
| `interopDataCount` | 4 bytes | 64 | 32 |
| `interopData` | pointer | 72 | 36 |
| `windowsRuntimeFactoryCount` | 4 bytes | 80 | 40 |
| `windowsRuntimeFactoryTable` | pointer | 88 | 44 |
| `codeGenModulesCount` | 4 bytes | 96 | 48 |
| `codeGenModules` | pointer | 104 | 52 |
| size | | 112 | 56 |

**Unity 2020.2.4 to 2022.1.0b6**

Metadata layouts 27.1, 27.2, 29.0, 31.0.

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `reversePInvokeWrapperCount` | 4 bytes | 0 | 0 |
| `reversePInvokeWrappers` | pointer | 8 | 4 |
| `genericMethodPointersCount` | 4 bytes | 16 | 8 |
| `genericMethodPointers` | pointer | 24 | 12 |
| `genericAdjustorThunks` | pointer | 32 | 16 |
| `invokerPointersCount` | 4 bytes | 40 | 20 |
| `invokerPointers` | pointer | 48 | 24 |
| `unresolvedVirtualCallCount` | 4 bytes | 56 | 28 |
| `unresolvedVirtualCallPointers` | pointer | 64 | 32 |
| `interopDataCount` | 4 bytes | 72 | 36 |
| `interopData` | pointer | 80 | 40 |
| `windowsRuntimeFactoryCount` | 4 bytes | 88 | 44 |
| `windowsRuntimeFactoryTable` | pointer | 96 | 48 |
| `codeGenModulesCount` | 4 bytes | 104 | 52 |
| `codeGenModules` | pointer | 112 | 56 |
| size | | 120 | 60 |

**Unity 2022.1.0b7 to 6000.7.0**

Metadata layouts 29.1, 31.1, 35, 38, 39, 104, 105, 106, 106.1, 108, 110, 112.

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `reversePInvokeWrapperCount` | 4 bytes | 0 | 0 |
| `reversePInvokeWrappers` | pointer | 8 | 4 |
| `genericMethodPointersCount` | 4 bytes | 16 | 8 |
| `genericMethodPointers` | pointer | 24 | 12 |
| `genericAdjustorThunks` | pointer | 32 | 16 |
| `invokerPointersCount` | 4 bytes | 40 | 20 |
| `invokerPointers` | pointer | 48 | 24 |
| `unresolvedIndirectCallCount` | 4 bytes | 56 | 28 |
| `unresolvedVirtualCallPointers` | pointer | 64 | 32 |
| `unresolvedInstanceCallPointers` | pointer | 72 | 36 |
| `unresolvedStaticCallPointers` | pointer | 80 | 40 |
| `interopDataCount` | 4 bytes | 88 | 44 |
| `interopData` | pointer | 96 | 48 |
| `windowsRuntimeFactoryCount` | 4 bytes | 104 | 52 |
| `windowsRuntimeFactoryTable` | pointer | 112 | 56 |
| `codeGenModulesCount` | 4 bytes | 120 | 60 |
| `codeGenModules` | pointer | 128 | 64 |
| size | | 136 | 68 |

### Il2CppMetadataRegistration

**Unity 5.3.0 to 5.3.1**

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `genericClassesCount` | 4 bytes | 0 | 0 |
| `genericClasses` | pointer | 8 | 4 |
| `genericInstsCount` | 4 bytes | 16 | 8 |
| `genericInsts` | pointer | 24 | 12 |
| `genericMethodTableCount` | 4 bytes | 32 | 16 |
| `genericMethodTable` | pointer | 40 | 20 |
| `typesCount` | 4 bytes | 48 | 24 |
| `types` | pointer | 56 | 28 |
| `methodSpecsCount` | 4 bytes | 64 | 32 |
| `methodSpecs` | pointer | 72 | 36 |
| `methodReferencesCount` | 4 bytes | 80 | 40 |
| `methodReferences` | pointer | 88 | 44 |
| `fieldOffsetsCount` | 4 bytes | 96 | 48 |
| `fieldOffsets` | pointer | 104 | 52 |
| `typeDefinitionsSizesCount` | 4 bytes | 112 | 56 |
| `typeDefinitionsSizes` | pointer | 120 | 60 |
| size | | 128 | 64 |

**Unity 5.3.2 to 6000.6.0a5**

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `genericClassesCount` | 4 bytes | 0 | 0 |
| `genericClasses` | pointer | 8 | 4 |
| `genericInstsCount` | 4 bytes | 16 | 8 |
| `genericInsts` | pointer | 24 | 12 |
| `genericMethodTableCount` | 4 bytes | 32 | 16 |
| `genericMethodTable` | pointer | 40 | 20 |
| `typesCount` | 4 bytes | 48 | 24 |
| `types` | pointer | 56 | 28 |
| `methodSpecsCount` | 4 bytes | 64 | 32 |
| `methodSpecs` | pointer | 72 | 36 |
| `fieldOffsetsCount` | 4 bytes | 80 | 40 |
| `fieldOffsets` | pointer | 88 | 44 |
| `typeDefinitionsSizesCount` | 4 bytes | 96 | 48 |
| `typeDefinitionsSizes` | pointer | 104 | 52 |
| `metadataUsagesCount` | pointer-sized number | 112 | 56 |
| `metadataUsages` | pointer | 120 | 60 |
| size | | 128 | 64 |

**Unity 6000.6.0a6 to 6000.6.0a7**

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `genericClassesCount` | 4 bytes | 0 | 0 |
| `genericClasses` | pointer | 8 | 4 |
| `genericInstsCount` | 4 bytes | 16 | 8 |
| `genericInsts` | pointer | 24 | 12 |
| `genericMethodTableCount` | 4 bytes | 32 | 16 |
| `genericMethodTable` | pointer | 40 | 20 |
| `typesCount` | 4 bytes | 48 | 24 |
| `types` | pointer | 56 | 28 |
| `methodSpecsCount` | 4 bytes | 64 | 32 |
| `methodSpecs` | pointer | 72 | 36 |
| `fieldOffsetsCount` | 4 bytes | 80 | 40 |
| `fieldOffsets` | pointer | 88 | 44 |
| `typeDefinitionsSizesCount` | 4 bytes | 96 | 48 |
| `typeDefinitionsSizes` | pointer | 104 | 52 |
| `metadataUsagesCount` | pointer-sized number | 112 | 56 |
| `metadataUsages` | pointer | 120 | 60 |
| `alwaysInitMetadataUsagesCount` | pointer-sized number | 128 | 64 |
| `alwaysInitMetadataUsages` | pointer | 136 | 68 |
| size | | 144 | 72 |

**Unity 6000.6.0b1 to 6000.7.0**

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `genericClassesCount` | 4 bytes | 0 | 0 |
| `genericClasses` | pointer | 8 | 4 |
| `genericInstsCount` | 4 bytes | 16 | 8 |
| `genericInsts` | pointer | 24 | 12 |
| `typesCount` | 4 bytes | 32 | 16 |
| `types` | pointer | 40 | 20 |
| `fieldOffsetsCount` | 4 bytes | 48 | 24 |
| `fieldOffsets` | pointer | 56 | 28 |
| `typeDefinitionsSizesCount` | 4 bytes | 64 | 32 |
| `typeDefinitionsSizes` | pointer | 72 | 36 |
| `metadataUsagesCount` | pointer-sized number | 80 | 40 |
| `metadataUsages` | pointer | 88 | 44 |
| `alwaysInitMetadataUsagesCount` | pointer-sized number | 96 | 48 |
| `alwaysInitMetadataUsages` | pointer | 104 | 52 |
| size | | 112 | 56 |

### Il2CppCodeGenModule

**Unity 2019.1.0 to 2020.1.17**

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `moduleName` | pointer | 0 | 0 |
| `methodPointerCount` | 4 bytes | 8 | 4 |
| `methodPointers` | pointer | 16 | 8 |
| `invokerIndices` | pointer | 24 | 12 |
| `reversePInvokeWrapperCount` | 4 bytes | 32 | 16 |
| `reversePInvokeWrapperIndices` | pointer | 40 | 20 |
| `rgctxRangesCount` | 4 bytes | 48 | 24 |
| `rgctxRanges` | pointer | 56 | 28 |
| `rgctxsCount` | 4 bytes | 64 | 32 |
| `rgctxs` | pointer | 72 | 36 |
| `debuggerMetadata` | pointer | 80 | 40 |
| size | | 88 | 44 |

**Unity 2019.4.21 to 2019.4.40**

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `moduleName` | pointer | 0 | 0 |
| `methodPointerCount` | 4 bytes | 8 | 4 |
| `methodPointers` | pointer | 16 | 8 |
| `adjustorThunkCount` | 4 bytes | 24 | 12 |
| `adjustorThunks` | pointer | 32 | 16 |
| `invokerIndices` | pointer | 40 | 20 |
| `reversePInvokeWrapperCount` | 4 bytes | 48 | 24 |
| `reversePInvokeWrapperIndices` | pointer | 56 | 28 |
| `rgctxRangesCount` | 4 bytes | 64 | 32 |
| `rgctxRanges` | pointer | 72 | 36 |
| `rgctxsCount` | 4 bytes | 80 | 40 |
| `rgctxs` | pointer | 88 | 44 |
| `debuggerMetadata` | pointer | 96 | 48 |
| size | | 104 | 52 |

**Unity 2020.2.0 to 2020.2.3**

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `moduleName` | pointer | 0 | 0 |
| `methodPointerCount` | 4 bytes | 8 | 4 |
| `methodPointers` | pointer | 16 | 8 |
| `invokerIndices` | pointer | 24 | 12 |
| `reversePInvokeWrapperCount` | 4 bytes | 32 | 16 |
| `reversePInvokeWrapperIndices` | pointer | 40 | 20 |
| `rgctxRangesCount` | 4 bytes | 48 | 24 |
| `rgctxRanges` | pointer | 56 | 28 |
| `rgctxsCount` | 4 bytes | 64 | 32 |
| `rgctxs` | pointer | 72 | 36 |
| `debuggerMetadata` | pointer | 80 | 40 |
| `customAttributeCacheGenerator` | pointer | 88 | 44 |
| `moduleInitializer` | pointer | 96 | 48 |
| `staticConstructorTypeIndices` | pointer | 104 | 52 |
| `metadataRegistration` | pointer | 112 | 56 |
| `codeRegistaration` | pointer | 120 | 60 |
| size | | 128 | 64 |

**Unity 2020.2.4 to 2021.1.0**

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `moduleName` | pointer | 0 | 0 |
| `methodPointerCount` | 4 bytes | 8 | 4 |
| `methodPointers` | pointer | 16 | 8 |
| `adjustorThunkCount` | 4 bytes | 24 | 12 |
| `adjustorThunks` | pointer | 32 | 16 |
| `invokerIndices` | pointer | 40 | 20 |
| `reversePInvokeWrapperCount` | 4 bytes | 48 | 24 |
| `reversePInvokeWrapperIndices` | pointer | 56 | 28 |
| `rgctxRangesCount` | 4 bytes | 64 | 32 |
| `rgctxRanges` | pointer | 72 | 36 |
| `rgctxsCount` | 4 bytes | 80 | 40 |
| `rgctxs` | pointer | 88 | 44 |
| `debuggerMetadata` | pointer | 96 | 48 |
| `customAttributeCacheGenerator` | pointer | 104 | 52 |
| `moduleInitializer` | pointer | 112 | 56 |
| `staticConstructorTypeIndices` | pointer | 120 | 60 |
| `metadataRegistration` | pointer | 128 | 64 |
| `codeRegistaration` | pointer | 136 | 68 |
| size | | 144 | 72 |

**Unity 2021.2.0 to 6000.6.0a7**

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `moduleName` | pointer | 0 | 0 |
| `methodPointerCount` | 4 bytes | 8 | 4 |
| `methodPointers` | pointer | 16 | 8 |
| `adjustorThunkCount` | 4 bytes | 24 | 12 |
| `adjustorThunks` | pointer | 32 | 16 |
| `invokerIndices` | pointer | 40 | 20 |
| `reversePInvokeWrapperCount` | 4 bytes | 48 | 24 |
| `reversePInvokeWrapperIndices` | pointer | 56 | 28 |
| `rgctxRangesCount` | 4 bytes | 64 | 32 |
| `rgctxRanges` | pointer | 72 | 36 |
| `rgctxsCount` | 4 bytes | 80 | 40 |
| `rgctxs` | pointer | 88 | 44 |
| `debuggerMetadata` | pointer | 96 | 48 |
| `moduleInitializer` | pointer | 104 | 52 |
| `staticConstructorTypeIndices` | pointer | 112 | 56 |
| `metadataRegistration` | pointer | 120 | 60 |
| `codeRegistaration` | pointer | 128 | 64 |
| size | | 136 | 68 |

**Unity 6000.6.0b1 to 6000.7.0**

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `moduleName` | pointer | 0 | 0 |
| `methodPointerCount` | 4 bytes | 8 | 4 |
| `methodPointers` | pointer | 16 | 8 |
| `adjustorThunkCount` | 4 bytes | 24 | 12 |
| `adjustorThunks` | pointer | 32 | 16 |
| `reversePInvokeWrapperCount` | 4 bytes | 40 | 20 |
| `reversePInvokeWrapperIndices` | pointer | 48 | 24 |
| `debuggerMetadata` | pointer | 56 | 28 |
| `moduleInitializer` | pointer | 64 | 32 |
| `metadataRegistration` | pointer | 72 | 36 |
| `codeRegistaration` | pointer | 80 | 40 |
| size | | 88 | 44 |

### Il2CppType

**Unity 5.3.0 to 2020.1.17**

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `data` | `Il2CppType.data` | 0 | 0 |
| `attrs` | 16 bits | 8 | 4 |
| `type` | 8 bits | 10 | 6 |
| `num_mods` | 6 bits | 11 | 7 |
| `byref` | 1 bit | 11, bit 6 | 7, bit 6 |
| `pinned` | 1 bit | 11, bit 7 | 7, bit 7 |
| size | | 16 | 8 |

**Unity 2020.2.0 to 2020.3.33**

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `data` | `Il2CppType.data` | 0 | 0 |
| `attrs` | 16 bits | 8 | 4 |
| `type` | 8 bits | 10 | 6 |
| `num_mods` | 6 bits | 11 | 7 |
| `byref` | 1 bit | 11, bit 6 | 7, bit 6 |
| `pinned` | 1 bit | 11, bit 7 | 7, bit 7 |
| size | | 16 | 8 |

**Unity 2021.1.0 to 6000.7.0**

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `data` | `Il2CppType.data` | 0 | 0 |
| `attrs` | 16 bits | 8 | 4 |
| `type` | 8 bits | 10 | 6 |
| `num_mods` | 5 bits | 11 | 7 |
| `byref` | 1 bit | 11, bit 5 | 7, bit 5 |
| `pinned` | 1 bit | 11, bit 6 | 7, bit 6 |
| `valuetype` | 1 bit | 11, bit 7 | 7, bit 7 |
| size | | 16 | 8 |

### Il2CppGenericInst

**Unity 5.3.0 to 6000.7.0**

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `type_argc` | 4 bytes | 0 | 0 |
| `type_argv` | pointer | 8 | 4 |
| size | | 16 | 8 |

### Il2CppGenericContext

**Unity 5.3.0 to 6000.7.0**

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `class_inst` | pointer | 0 | 0 |
| `method_inst` | pointer | 8 | 4 |
| size | | 16 | 8 |

### Il2CppGenericClass

**Unity 5.3.0 to 2020.1.17**

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `typeDefinitionIndex` | 4 bytes | 0 | 0 |
| `context` | `Il2CppGenericContext` | 8 | 4 |
| `cached_class` | pointer | 24 | 12 |
| size | | 32 | 16 |

**Unity 2020.2.0 to 6000.6.0a5**

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `type` | pointer | 0 | 0 |
| `context` | `Il2CppGenericContext` | 8 | 4 |
| `cached_class` | pointer | 24 | 12 |
| size | | 32 | 16 |

**Unity 6000.6.0a6 to 6000.7.0**

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `type` | pointer | 0 | 0 |
| `class_inst` | pointer | 8 | 4 |
| `cached_class` | pointer | 16 | 8 |
| size | | 24 | 12 |

### Il2CppArrayType

**Unity 5.3.0 to 6000.7.0**

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `etype` | pointer | 0 | 0 |
| `rank` | 1 bytes | 8 | 4 |
| `numsizes` | 1 bytes | 9 | 5 |
| `numlobounds` | 1 bytes | 10 | 6 |
| `sizes` | pointer | 16 | 8 |
| `lobounds` | pointer | 24 | 12 |
| size | | 32 | 16 |

### Il2CppMethodSpec

**Unity 5.3.0 to 6000.7.0**

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `methodDefinitionIndex` | 4 bytes | 0 | 0 |
| `classIndexIndex` | 4 bytes | 4 | 4 |
| `methodIndexIndex` | 4 bytes | 8 | 8 |
| size | | 12 | 12 |

### Il2CppGenericMethodFunctionsDefinitions

**Unity 5.3.0 to 2020.2.3**

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `genericMethodIndex` | 4 bytes | 0 | 0 |
| `indices` | `Il2CppGenericMethodIndices` | 4 | 4 |
| size | | 12 | 12 |

**Unity 2019.4.21 to 6000.6.0a7**

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `genericMethodIndex` | 4 bytes | 0 | 0 |
| `indices` | `Il2CppGenericMethodIndices` | 4 | 4 |
| size | | 16 | 16 |

**Unity 6000.6.0b1 to 6000.7.0**

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `genericMethodIndex` | 4 bytes | 0 | 0 |
| `methodIndex` | 4 bytes | 4 | 4 |
| `invokerIndex` | 4 bytes | 8 | 8 |
| size | | 12 | 12 |

### Il2CppTypeDefinitionSizes

**Unity 5.3.0 to 6000.7.0**

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `instance_size` | 4 bytes | 0 | 0 |
| `native_size` | 4 bytes | 4 | 4 |
| `static_fields_size` | 4 bytes | 8 | 8 |
| `thread_static_fields_size` | 4 bytes | 12 | 12 |
| size | | 16 | 16 |

### Il2CppTokenAdjustorThunkPair

**Unity 2019.4.21 to 6000.7.0**

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `token` | 4 bytes | 0 | 0 |
| `adjustorThunk` | pointer | 8 | 4 |
| size | | 16 | 8 |

### Il2CppTokenIndexPair

**Unity 2019.1.0 to 2020.1.17**

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `token` | 4 bytes | 0 | 0 |
| `index` | 4 bytes | 4 | 4 |
| size | | 8 | 8 |

### Il2CppTokenIndexMethodTuple

**Unity 2019.3.0 to 2020.1.17**

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `token` | 4 bytes | 0 | 0 |
| `index` | 4 bytes | 4 | 4 |
| `method` | pointer | 8 | 8 |
| `genericMethodIndex` | 4 bytes | 16 | 12 |
| size | | 24 | 16 |

**Unity 2020.2.0 to 6000.7.0**

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `token` | 4 bytes | 0 | 0 |
| `index` | 4 bytes | 4 | 4 |
| `method` | pointer | 8 | 8 |
| `__genericMethodIndex` | 4 bytes | 16 | 12 |
| size | | 24 | 16 |

### Il2CppTokenRangePair

**Unity 2019.1.0 to 6000.7.0**

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `token` | 4 bytes | 0 | 0 |
| `range` | `Il2CppRange` | 4 | 4 |
| size | | 12 | 12 |

### Il2CppRGCTXDefinition

**Unity 5.3.0 to 2020.1.17**

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `type` | 4 bytes | 0 | 0 |
| `data` | `Il2CppRGCTXDefinitionData` | 4 | 4 |
| size | | 8 | 8 |

**Unity 2020.2.0 to 2020.3.33**

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `type` | 4 bytes | 0 | 0 |
| `data` | `Il2CppRGCTXDefinitionData` | 4 | 4 |
| size | | 8 | 8 |

**Unity 2021.1.0 to 6000.5.11**

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `type` | 4 bytes | 0 | 0 |
| `data` | pointer | 8 | 4 |
| size | | 16 | 8 |

**Unity 6000.6.0a5 to 6000.6.0a7**

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `type` | 4 bytes | 0 | 0 |
| `data` | `Il2CppRGCTXDefinitionData` | 4 | 4 |
| size | | 8 | 8 |

**Unity 6000.6.0b1 to 6000.7.0**

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `type` | 4 bytes | 0 | 0 |
| `data` | `Il2CppRGCTXDefinitionData` | 4 | 4 |
| size | | 8 | 8 |

### Il2CppRGCTXConstrainedData

**Unity 2021.2.0 to 6000.5.11**

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `__typeIndex` | 4 bytes | 0 | 0 |
| `__encodedMethodIndex` | 4 bytes | 4 | 4 |
| size | | 8 | 8 |

### Il2CppMarshalingFunctions

**Unity 5.3.0 to 5.5.6**

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `marshal_to_native_func` | pointer | 0 | 0 |
| `marshal_from_native_func` | pointer | 8 | 4 |
| `marshal_cleanup_func` | pointer | 16 | 8 |
| size | | 24 | 12 |

### Il2CppInteropData

**Unity 5.6.0 to 6000.7.0**

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `delegatePInvokeWrapperFunction` | pointer | 0 | 0 |
| `pinvokeMarshalToNativeFunction` | pointer | 8 | 4 |
| `pinvokeMarshalFromNativeFunction` | pointer | 16 | 8 |
| `pinvokeMarshalCleanupFunction` | pointer | 24 | 12 |
| `createCCWFunction` | pointer | 32 | 16 |
| `guid` | pointer | 40 | 20 |
| `type` | pointer | 48 | 24 |
| size | | 56 | 28 |

### Il2CppWindowsRuntimeFactoryTableEntry

**Unity 2018.4.18 to 6000.7.0**

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `type` | pointer | 0 | 0 |
| `createFactoryFunction` | pointer | 8 | 4 |
| size | | 16 | 8 |

### Il2CppCodeGenOptions

**Unity 5.3.5 to 2020.1.10**

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `enablePrimitiveValueTypeGenericSharing` | 1 bytes | 0 | 0 |
| size | | 1 | 1 |

**Unity 2019.4.15 to 2021.1.0**

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `enablePrimitiveValueTypeGenericSharing` | 1 bytes | 0 | 0 |
| `maximumRuntimeGenericDepth` | 4 bytes | 4 | 4 |
| size | | 8 | 8 |

**Unity 2021.2.0 to 6000.7.0**

| Member | Kind | 64-bit | 32-bit |
| --- | --- | --- | --- |
| `enablePrimitiveValueTypeGenericSharing` | 1 bytes | 0 | 0 |
| `maximumRuntimeGenericDepth` | 4 bytes | 4 | 4 |
| `recursiveGenericIterations` | 4 bytes | 8 | 8 |
| size | | 12 | 12 |
