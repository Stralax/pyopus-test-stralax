CC=gcc
CCOPTS=-fPIC -DLINUX
CCOPTSI386=-m32
CCOPTSAMD64=-m64
INCLUDES=-I/usr/include/python2.5 \
	-I/usr/lib/python2.5/site-packages/numpy/core/include/numpy
LINKER=ld
LINKOPTS=-shared
LINKLIBS=
LIBNAME=_hspice_read
SOURCE=hspice_read.c
INSTALLDIR=../../simulator

# Determine architecture
ifndef HOSTTYPE
	HOSTTYPE := $(shell echo $$HOSTTYPE)
endif

ifeq ($(HOSTTYPE),x86_64)
	ALL_TARGET=amd64
else
	ALL_TARGET=i386
endif

all: $(ALL_TARGET)

amd64: $(LIBNAME)_amd64.so

$(LIBNAME)_amd64.so: $(SOURCE)
	$(CC) $(CCOPTS) $(CCOPTSAMD64) $(INCLUDES) -c $(SOURCE) -o $(LIBNAME).o
	$(LINKER) $(LINKOPTS) -o $@ $(LIBNAME).o $(LINKLIBS)
	cp $@ $(INSTALLDIR)

i386: $(LIBNAME)_i386.so

$(LIBNAME)_i386.so: $(SOURCE)
	$(CC) $(CCOPTS) $(CCOPTSI386) $(INCLUDES) -c $(SOURCE) -o $(LIBNAME).o
	$(LINKER) $(LINKOPTS) -o $@ $(LIBNAME).o $(LINKLIBS)
	cp $@ $(INSTALLDIR)

clean:
	rm *.o *.so
