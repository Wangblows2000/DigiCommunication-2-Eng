#!/bin/sh
# Build gbarun against a static libmgba. MGBA=path to mgba source with build/ (cmake -DBUILD_QT=OFF -DBUILD_SDL=OFF -DBUILD_STATIC=ON -DBUILD_SHARED=OFF ...)
MGBA=${MGBA:-/home/user/mgba}
cd "$(dirname "$0")"
D=$(grep C_DEFINES "$MGBA/build/CMakeFiles/mgba.dir/flags.make" | cut -d= -f2-)
gcc -O2 $D -o gbarun gbarun.c -I"$MGBA/include" -I"$MGBA/build/include" "$MGBA/build/libmgba.a" -lpng -lz -lm -lpthread -llzma -lfreetype
