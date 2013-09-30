CC=gcc
INCLUDES=-I/usr/include/python2.7 \
	-I/usr/lib/pyshared/python2.7/numpy/core/include/numpy/ \
	-I/usr/share/pyshared/numpy/core/include/numpy \
	-I../libf2c
CCOPTS=-fPIC -DLINUX $(INCLUDES) -g
LINKER=gcc
LINKOPTS=-shared
LINKLIBS=-lm
LIBNAME=_sobol
OBJECTS=sobol.o
INSTALLDIR=../../pyopus/misc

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
