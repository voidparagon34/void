## 1.1.0 (Implemented / In Progress)

# dictionaries/maps

• Literal: {"name": "Ada", "age": 36}, and {} is empty `{IMPLEMENTED}`

• Keys: text or whole numbers only. A decimal, true/false, or list key is an error: Dictionary keys must be text or whole numbers. Python treats 1 and 1.0 as the same key, so convert whole floats to ints. A duplicate key in a literal is an error `{IMPLEMENTED}`

• Read: d["name"]. A missing key is Key "x" not found (line N), never a silent nothing `{IMPLEMENTED}`

• Write: d["x"] = 5 creates or updates the key. It nests with lists: d["rows"][0] = 1. It calls assign on the root, so a watch d: reacts, as with lists `{IMPLEMENTED}`

<<<<<<< HEAD
• Remove: remove at "x" from d, using your existing word. append on a dictionary is an error `{IMPLEMENTED}`

• Other tools: "x" in d checks keys. size(d) gives the entry count. keys(d) and values(d) return lists. each k in d: loops over keys, in insertion order. Write that last point in LANGUAGE.md, because programs will depend on it `{IMPLEMENTED}`
=======
• Remove: remove at "x" from d, using existing word. append on a dictionary is an error.

• Other tools: "x" in d checks keys. size(d) gives the entry count. keys(d) and values(d) return lists. each k in d: loops over keys, in insertion order.
>>>>>>> a7b607c897dd9afae8b01ede91e87b1b1007dffd

• Display: {"a": 1, "b": [2]}. Dictionaries copy on store, and == ignores order. type_name gives dictionary `{IMPLEMENTED}`

• Quotes in text holes: inside "...#(d[\"a\"])...", quotes need \", since the string would otherwise end. Test it `{IMPLEMENTED}`
