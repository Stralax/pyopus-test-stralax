CC=gcc
INCLUDES=-I/usr/include/python2.7 \
	-I/usr/lib/pyshared/python2.7/numpy/core/include/numpy/ \
	-I/usr/share/pyshared/numpy/core/include/numpy \
	-I../libf2c
CCOPTS=-fPIC -DLINUX $(INCLUDES) -g
LINKER=gcc
LINKOPTS=-shared
LINKLIBS=../libf2c/libf2c.a -lm
LIBNAME=_lvns
OBJECTS=lvns.o lvlcmm.o lvumm.o lvuns.o
INSTALLDIR=../../pyopus/problems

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
