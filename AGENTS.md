# Working on the port

Search the pinned openWEPP tree for the implementation before translating a routine. Bring over complete modules when they fit. Use the pinned WEPP Forest source for branch order, numerical precision and state updates. A source path in the module is enough provenance for a direct translation.

Land working translations even while their callers are under construction. Describe what the executable actually runs. Use a real deck as soon as pieces connect. When a number differs, save the input, date, quantity and both values so the next person can reproduce it. Keep moving on independent code.

Build with Cargo. The sample and the side-by-side replay command are in README.md.
