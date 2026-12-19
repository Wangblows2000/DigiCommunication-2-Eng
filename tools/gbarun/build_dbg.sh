#!/bin/sh
# Build gbadbg (watchpoints/breakpoints) against libmgba built with debuggers:
#   cd $MGBA && mkdir build-dbg && cd build-dbg && cmake .. -DBUILD_QT=OFF -DBUILD_SDL=OFF \
#     -DBUILD_STATIC=ON -DBUILD_SHARED=OFF -DUSE_DEBUGGERS=ON -DUSE_EDITLINE=OFF -DBUILD_LTO=OFF \
#     -DUSE_LUA=OFF -DUSE_FFMPEG=OFF -DUSE_SQLITE3=OFF -DUSE_LIBZIP=OFF -DUSE_MINIZIP=OFF -DUSE_ELF=OFF && make -j4 mgba
MGBA=${MGBA:-/home/user/mgba}
cd "$(dirname "$0")"
D=$(grep C_DEFINES "$MGBA/build-dbg/CMakeFiles/mgba.dir/flags.make" | cut -d= -f2-)
gcc -O2 $D -o gbadbg gbadbg.c -I"$MGBA/include" -I"$MGBA/build-dbg/include" "$MGBA/build-dbg/libmgba.a" -lpng -lz -lm -lpthread -llzma -lfreetype
