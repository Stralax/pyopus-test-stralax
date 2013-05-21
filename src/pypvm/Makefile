CC=gcc
INCLUDES=-I/usr/include/python2.7 \
	-I/usr/lib/pyshared/python2.7/numpy/core/include/numpy/ \
	-I/usr/share/pyshared/numpy/core/include/numpy
CCOPTS=-fPIC -DLINUX $(INCLUDES)
LINKER=gcc
LINKOPTS=-shared 
LINKLIBS=-lpvm3 -lfpvm3 -lgpvm3 -lpvmtrc
LIBNAME=_pypvm_core
OBJECTS=pypvm_coremodule.o
INSTALLDIR=../../pyopus/parallel

all: library 

library: $(LIBNAME).so

%.o: %.c
	$(CC) $(CCOPTS) $(INCLUDES) -c $< -o $@

%.o: %.cpp
	$(CPP) $(CCOPTS) $(INCLUDES) -c $< -o $@

$(LIBNAME).so: $(OBJECTS)
	$(LINKER) $(LINKOPTS) -o $@ $(OBJECTS) $(LINKLIBS)
	cp $@ $(INSTALLDIR)

clean:
	rm -f *.o *.so

