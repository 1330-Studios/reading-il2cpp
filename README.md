# How to read an IL2CPP game

By 1330 Studios LLC

This goes through a Unity IL2CPP game in the order you'd read it: open the metadata, find your way around the DLL, put names on the functions, then make sense of the code. It covers the final releases of Unity 5.3 to 6000.7. Their `global-metadata.dat` has versions from 16 to 112. The numbers in between that only patch, alpha and beta builds use [aren't covered](LAYOUTS.md#builds-that-arent-covered).

The details are in two other files. [IL2CPP.md](IL2CPP.md) describes the format, and [LAYOUTS.md](LAYOUTS.md) lists every field of every version. `layouts.json` has the same lists for your own tools. There's also [a reader in Python](#try-it) that does steps 1 to 7.

## What you have

Unity turns the game's C# into C++ and compiles that. What you want back ends up in two files:

- `global-metadata.dat` has the names of types, methods and fields, the strings and the constants. It has no code and no addresses.
- `GameAssembly.dll` has the code and the tables that lead to it. It has almost no names.

So most of the work is connecting the two.

## 1. Open the header

The metadata file starts with `AF 1B B1 FA`, then a version number, then a list of tables. Each table has an offset and a size, and from version 38 on also a row count. That's 192 to 548 bytes, and it's all you need to get going. You don't have to parse the tables.

Check that each table ends inside the file, and add offset and size in 64 bits. In 32 bits the sum can wrap around and a broken table looks fine.

The version number doesn't always tell you the layout. Unity changed the format several times without changing the number, and 24 stands for seven different layouts. Try each layout that uses the number and keep all that fit. Sometimes two fit and nothing in this file tells them apart, so you settle it in step 4. [This table](IL2CPP.md#the-metadata-file) says how to separate each pair.

## 2. Read a field

Rows have a fixed size within a file, so you can compute where any field is:

```
table offset + row * row size + widths of the fields before it
```

`example.dat` is a tiny version 39 file with two types. The entry for `typeDefinitions` in its header is at 236:

```
38 02 00 00  90 00 00 00  02 00 00 00
```

That's offset 568, 144 bytes, 2 rows, so a row is 72 bytes and type 1 starts at 568 + 72 = 640. Its first field is `nameIndex`:

```
02 00 00 00
```

The names start at 392, so this one is at 394, and there's `T` followed by a zero byte.

Through 35 nearly every index takes 4 bytes. From 38 on many take 1, 2 or 4 bytes depending on how many rows the target table has: 1 for up to 255, 2 for up to 65,535. If you assume 4, you lose your place after the first row. Some widths depend on counts that are in the DLL, but you can [work them out from the header](IL2CPP.md#widths-that-depend-on-the-binary). An index with all bits set means there's nothing.

To find a type by name, compare the bytes in place and stop at the first difference. There's no need to make a string of every name in the game.

## 3. Go from types to members

An image is one of the original .NET assemblies. It has a first type and a count. A type has a first method and a count, a first field and a count, and so on. From 110 on the method count includes generated methods, which are [stored elsewhere](IL2CPP.md#how-the-rows-hang-together). [This table](IL2CPP.md#how-the-rows-hang-together) has all of them.

Methods point back to their type. Fields don't, and types aren't sorted by their first field, so a binary search there gives you wrong answers. Go through the types once if you need the owner of every field.

Default values are in their own tables, sorted by field or parameter, so you can binary search them. For all of them at once, walk both lists together. Attributes have a table sorted by token from 24.1 on, but only within each image, so search just the image's rows.

The values themselves are packed. From 29 on, 32-bit integers and string lengths are compressed, and through 27 a string's length counts UTF-16 units although the text is UTF-8. [IL2CPP.md](IL2CPP.md#how-the-rows-hang-together) has the encoding.

## 4. Find the two structs in the DLL

Everything in the DLL hangs off two structs, `Il2CppCodeRegistration` and `Il2CppMetadataRegistration`. They have no symbols, so you have to find them.

You could scan the data for them, but the DLL already has an index. Its relocations list every place in the data that holds an address. In both structs, counts and addresses follow each other in [a known pattern](IL2CPP.md#layout-of-the-two-structs), so keep only the places where the relocations fit it.

Then check a number you know. `Il2CppMetadataRegistration` has the number of type definitions in it, for most versions twice. `Il2CppCodeRegistration` has the number of images or, before 24.2, the number of method pointers.

Don't stop at the first match. A game with 7 images has a lot of sevens in it. Before you accept a match, check these too:

- In the tested games `genericMethodPointersCount` was one more than the highest index into that list in the generic method table. The runtime only needs it to be higher than every index.
- From 24.2 on, the names of the modules are the names of the images, in any order.
- `fieldOffsetsCount` is the number of type definitions, or the number of fields through Unity 5.3.6 and in 5.4.0.

If two layouts were left from step 1, the one whose structs pass is the right one. Two pairs need [another check](IL2CPP.md#the-metadata-file): 27.1 and 27.2, and 106 and 106.1.

If the DLL is packed there's nothing to find on disk.

## 5. Get the method addresses

Through 24.1b it's one list, `methodPointers[methodIndex]`. An index of -1 means the method has no code.

From 24.2 on each image has a module with its own list. Take the module with the image's name, since modules aren't in the order of the images. The method's token has its row in the lower three bytes, starting at 1:

```
module.methodPointers[row - 1]
```

Null means the method has no code. From 110 on most tokens aren't stored and you [count them](IL2CPP.md#how-the-rows-hang-together).

## 6. Get the generic methods

`List<int>.Add` isn't in that list, because it belongs to an instance of a generic type. The instances of generic types and methods are in `genericMethodTable`, or from 108 on in [two metadata tables](IL2CPP.md#how-they-are-found). Each entry leads to a spec, which has the method and its type arguments, and to a row of `genericMethodPointers`, which has the address.

Several instances can share one function. `List<string>` and `List<object>` do, for example. So when you go from an address to a name, keep all the names. Methods that have nothing to do with each other can end up at the same address too, if their code is identical.

## 7. Get the usage slots

Code doesn't contain the game's strings or type names directly. It loads them from slots in the data section, and the runtime fills a slot the first time it's used. On disk, from 27 on, the slot holds a number that says what goes there: bit 0 is set, bits 29 to 31 have the kind and bits 1 to 28 have the index. This is how you find out that a function uses the string `"Game Over"` or the class `Player`.

In the tested games all slots sat together in one block, but the runtime doesn't need that. Look for two or more next to each other, take everything around them that fits, and keep looking after the first block. This misses a slot on its own, which you can find through the code that loads it. From 106.1 on, slots for types have the address of an `Il2CppType` in them and are mixed in with the others.

From 19 to 24.5 the slots are zero on disk and [two lists](IL2CPP.md#how-code-refers-to-metadata) say what each one is for. Version 16 doesn't have those lists.

## 8. Read the code

Now the game's own methods have names and you know what the slots mean. Apart from the exported `il2cpp_` functions, the runtime's functions still have no names, and a function that several methods share has several. These are the parts that look odd at first:

- An instance method gets `this` first, or second if it returns a struct through a hidden pointer. Every method gets a `const MethodInfo*` last, often null. Through Unity 2018.2 a static method has an unused first parameter where `this` would be.
- Many methods start by checking a byte and filling their slots. You can skip that part.
- If a class has a static constructor, code checks whether the class is initialized before using its static members, and calls the runtime if it isn't.
- Object accesses usually have a null check and array accesses a bounds check. They lead to functions that throw. Reading a field of `this` often has no check, and a developer can turn the checks off.
- From Unity 5.5 on, a virtual call loads a pointer from the object's class at a fixed offset. [The offset gives you the slot](IL2CPP.md#where-the-vtable-is), and the slot gives you the method.

The functions for initializing and throwing have no names in the DLL, but methods call them so often and in such a fixed way that [you can find them](IL2CPP.md#finding-init-and-throw).

If you turn the code into text, a few things go wrong easily:

- Keep loads in order, and don't move one past a store. In `v = *p; *p = 5; return v;` you'd return 5.
- Keep a load even if nobody uses the value. It may be the null check.
- Give a value a name if it's used twice. If you don't, the lines can double in length with each step.
- A loop with two ways in can't be written as a plain `while`. Copy a block or keep a `goto`.
- Remove an initialization check only if the class is initialized on every path to it. In a loop, the check in the first round is the one that matters.

## What you don't get back

Local names, comments and the exact way an expression was written are lost. Unity usually removes code it finds unused before compiling, unless the developer told it to keep that code. Some games also encrypt the metadata, pack the DLL or load more code later.

## Try it

`reader.py` does steps 1 to 7 for 64-bit Windows games. It needs Python 3.10 or later and `layouts.json` next to it.

```
python reader.py global-metadata.dat GameAssembly.dll
```

That lists every method and generic instance with its address. Add the full name of a type to see just that type, with field offsets, constants and attributes:

```
python reader.py global-metadata.dat GameAssembly.dll System.AttributeUsageAttribute
```

```
0x14	mscorlib.dll	bool System.AttributeUsageAttribute::_allowMultiple
0x18063b580	mscorlib.dll	void System.AttributeUsageAttribute::.ctor(System.AttributeTargets validOn)
```

`--slots` lists the usage slots and `--helpers` the functions for initializing and throwing. Without a DLL you get only the names, so you can run it on `example.dat`. If an index or offset leads outside of its table, the reader stops with an error.

## How this was tested

The format was checked on 41 games for 64-bit Windows, with at least one for each of the 30 layouts. One had a packed DLL, so only its metadata was checked. The reader ran on the other 40. Most layouts were tested on one or two small games. The games and Unity's headers aren't in this repository, so you can't repeat those tests with it alone.

32-bit games and other platforms weren't tested. Something that was true in all of those games can still be a coincidence, and [IL2CPP.md](IL2CPP.md#what-the-runtime-relies-on) says what Unity's own code depends on.

## License

Copyright 2026 1330 Studios LLC

Use it for whatever you like under the [Apache License 2.0](LICENSE). If you pass it on or build on it, keep the credit in [NOTICE](NOTICE).

This project isn't sponsored by or affiliated with Unity Technologies. Unity is a trademark or registered trademark of Unity Technologies or its affiliates in the U.S. and elsewhere. IL2CPP is the name of a Unity technology, used here to say what this describes. The license covers no Unity software, headers or trademarks.
