all: pypvm_core.so

pypvm_coremodule.o: pypvm_coremodule.c
	gcc -g -DLINUX -I/usr/include/python2.4 -I/usr/lib/python2.4/site-packages/numpy/core/include/numpy -c pypvm_coremodule.c

pypvm_core.so: pypvm_coremodule.o
	ld -shared -o pypvm_core.so pypvm_coremodule.o -lpvm3 -lfpvm3 -lgpvm3 -lpvmtrc
	cp pypvm_core.so ../../iccad

clean:
	rm pypvm_core.so pypvm_coremodule.o
