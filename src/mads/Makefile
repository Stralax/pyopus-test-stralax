CC=gcc
CPP=g++
INCLUDES=-I/usr/include/python2.7 \
	-I/usr/lib/pyshared/python2.7/numpy/core/include/numpy/ \
	-I/usr/share/pyshared/numpy/core/include/numpy 
CCOPTS=-fPIC -DLINUX -O3 $(INCLUDES)
LINKER=g++
LINKOPTS=-shared
LINKLIBS=styrene/sty.a -lc -lm 
LIBNAME=_mads
OBJECTS=mads.o mdo.o
INSTALLDIR=../../pyopus/problems

all: library 

library: $(LIBNAME).so

%.o: %.c
	$(CC) $(CCOPTS) $(INCLUDES) -c $< -o $@

%.o: %.cpp
	$(CPP) $(CCOPTS) $(INCLUDES) -c $< -o $@

styrene/sty.a:
	cd styrene && $(MAKE)

$(LIBNAME).so: $(OBJECTS) styrene/sty.a
	$(LINKER) $(LINKOPTS) -o $@ $(OBJECTS) $(LINKLIBS)
	cp $@ $(INSTALLDIR)

clean:
	cd styrene && $(MAKE) clean
	rm -f *.o *.so
	