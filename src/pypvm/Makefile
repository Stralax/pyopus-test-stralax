CC=gcc
CCOPTS=-fPIC -DLINUX
INCLUDES=-I/usr/include/python2.6 \
	-I/usr/lib/pyshared/python2.6/numpy/core/include/numpy/ \
	-I/usr/share/pyshared/numpy/core/include/numpy
LINKER=ld
LINKOPTS=-shared 
LINKLIBS=-lpvm3 -lfpvm3 -lgpvm3 -lpvmtrc
LIBNAME=_pypvm_core
SOURCE=pypvm_coremodule.c
INSTALLDIR=../../pyopus/parallel

all: $(LIBNAME).so

$(LIBNAME).so: $(SOURCE)
	$(CC) $(CCOPTS) $(INCLUDES) -c $(SOURCE) -o $(LIBNAME).o
	$(LINKER) $(LINKOPTS) -o $@ $(LIBNAME).o $(LINKLIBS)
	cp $@ $(INSTALLDIR)

clean:
	rm *.o *.so
