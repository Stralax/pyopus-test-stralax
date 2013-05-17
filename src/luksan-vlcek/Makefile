CC=gcc
INCLUDES=-I/usr/include/python2.7 \
	-I/usr/lib/pyshared/python2.7/numpy/core/include/numpy/ \
	-I/usr/share/pyshared/numpy/core/include/numpy \
	-I../libf2c
CCOPTS=-fPIC -DLINUX $(INCLUDES)
LINKER=gcc
LINKOPTS=-shared
LINKLIBS=../libf2c/libf2c.a -lm
LIBNAME=_lvns
OBJECTS=lvns.o lvlcmm.o lvumm.o lvuns.o
INSTALLDIR=../../pyopus/problems

all: library

library: $(LIBNAME).so

lvns.o: lvns.c
	$(CC) $(CCOPTS) -c $< 

lvlcmm.o: lvlcmm.c
	$(CC) $(CCOPTS) -c $< 
	
lvumm.o: lvumm.c
	$(CC) $(CCOPTS) -c $< 

lvuns.o: lvuns.c
	$(CC) $(CCOPTS) -c $< 

$(LIBNAME).so: $(OBJECTS)
	$(LINKER) $(LINKOPTS) -o $@ $(OBJECTS) $(LINKLIBS)
	cp $@ $(INSTALLDIR)

clean:
	rm *.o *.so
