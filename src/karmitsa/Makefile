CC=gcc
INCLUDES=-I/usr/include/python3.4 -I../libf2c
CCOPTS=-fPIC -DLINUX -DPy_LIMITED_API=0x030A0000 -g
LINKER=gcc
LINKOPTS=-shared
LINKLIBS=../libf2c/libf2c.a -lm
LIBNAME=_karmitsa
OBJECTS=karmitsa.o tnsunc.o tnsboc.o tnsiec.o
INSTALLDIR=../../pyopus/problems

all: library 

library: $(LIBNAME).so

%.o: %.c
	$(CC) $(CCOPTS) $(INCLUDES) -c $< -o $@

%.o: %.cpp
	$(CXX) $(CCOPTS) $(INCLUDES) -c $< -o $@

$(LIBNAME).so: $(OBJECTS)
	$(LINKER) $(LINKOPTS) -o $@ $(OBJECTS) $(LINKLIBS)
	cp $@ $(INSTALLDIR)

clean:
	rm -f *.o *.so
