cd /tmp/Python-2.2.3
export CC="gcc -std=gnu89 -fwrapv -fno-strict-aliasing -w -fcommon" OPT="-O1"
./configure --prefix=/py --without-threads --without-cxx --build=x86_64-unknown-linux-gnu >/tmp/c.log 2>&1 || { tail -15 /tmp/c.log; tail -40 config.log; }
printf 'select selectmodule.c\ntime timemodule.c\nmath mathmodule.c -lm\n_socket socketmodule.c\nerrno errnomodule.c\n' > Modules/Setup.local
make -j6 python >/tmp/make.log 2>&1; tail -8 /tmp/make.log
mkdir -p /py && cp python /py/ && cp -r Lib /py/Lib
