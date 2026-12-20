# Skill gotchas (one line each: reference file, then the fact)

- references/emulator-qa.md: a debug "win" poke through a game-object pointer must check the object is still live (heap chunk in use); stale pointers after a stage corrupted the heap and posed as a build-only crash for a whole session (engine12).
- references/emulator-qa.md: mGBA watchpoints miss DMA and debugger bus writes (w32); when a watched victim shows no writer, watch the allocator metadata instead.
