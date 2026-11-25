#include "Python.h"
#include "structmember.h"

#include <cstddef>
#include <exception>
#include <new>

#include "Halton.hpp"
#include "Constants.hpp"

typedef struct {
	PyObject_HEAD
	GeneralizedHalton *gh;
	Py_ssize_t dim;
} GHObject;

static PyObject *GHType=NULL;

static int setCxxError() {
	try {
		throw;
	} catch (SizeError &e) {
		PyErr_SetString(PyExc_IndexError, e.what());
	} catch (std::bad_alloc &) {
		PyErr_NoMemory();
	} catch (std::exception &e) {
		PyErr_SetString(PyExc_RuntimeError, e.what());
	} catch (...) {
		PyErr_SetString(PyExc_RuntimeError, "Unknown C++ exception.");
	}
	return -1;
}

static int checkDim(unsigned long dim) {
	if (dim>HALTON_MAX_DIMENSION) {
		PyErr_Format(PyExc_ValueError, "Dimension must not exceed %d.", HALTON_MAX_DIMENSION);
		return 0;
	}
	return 1;
}

static int checkScrambling(PyObject *scrambling, Py_ssize_t minDim, Py_ssize_t *dimOut) {
	Py_ssize_t dim, i, j, n;
	PyObject *perm, *item;
	long v;

	if (PyUnicode_Check(scrambling) || PyBytes_Check(scrambling) || !PySequence_Check(scrambling)) {
		PyErr_SetString(PyExc_TypeError, "Scrambling must be a sequence of sequences of integers.");
		return 0;
	}
	dim=PySequence_Size(scrambling);
	if (dim<0)
		return 0;
	if (!checkDim((unsigned long)dim))
		return 0;
	if (dim<minDim) {
		PyErr_Format(PyExc_IndexError, "Scrambling must have at least %zd members.", minDim);
		return 0;
	}
	for (i=0; i<dim; i++) {
		perm=PySequence_GetItem(scrambling, i);
		if (!perm)
			return 0;
		if (PyUnicode_Check(perm) || PyBytes_Check(perm) || !PySequence_Check(perm)) {
			Py_DECREF(perm);
			PyErr_SetString(PyExc_TypeError, "Scrambling must be a sequence of sequences of integers.");
			return 0;
		}
		n=PySequence_Size(perm);
		if (n<0) {
			Py_DECREF(perm);
			return 0;
		}
		if (n!=(Py_ssize_t)PRIMES[i]) {
			Py_DECREF(perm);
			PyErr_Format(PyExc_IndexError,
				"Wrong scrambling size, for dimension %zd the scrambling size must be %u. Current size is %zd.",
				i+1, PRIMES[i], n);
			return 0;
		}
		for (j=0; j<n; j++) {
			item=PySequence_GetItem(perm, j);
			if (!item) {
				Py_DECREF(perm);
				return 0;
			}
			if (!PyLong_Check(item)) {
				Py_DECREF(item);
				Py_DECREF(perm);
				PyErr_SetString(PyExc_TypeError, "Scrambling must be a sequence of sequences of integers.");
				return 0;
			}
			v=PyLong_AsLong(item);
			Py_DECREF(item);
			if (v==-1 && PyErr_Occurred()) {
				Py_DECREF(perm);
				return 0;
			}
			if (v<0 || v>=(long)PRIMES[i]) {
				Py_DECREF(perm);
				PyErr_Format(PyExc_ValueError,
					"Scrambling for dimension %zd must contain integers between 0 and %u.", i+1, PRIMES[i]-1);
				return 0;
			}
		}
		Py_DECREF(perm);
	}
	if (dimOut)
		*dimOut=dim;
	return 1;
}

static GeneralizedHalton *getGH(PyObject *self) {
	GeneralizedHalton *gh=((GHObject *)self)->gh;
	if (!gh)
		PyErr_SetString(PyExc_RuntimeError, "Generator is not initialized.");
	return gh;
}

static int GH_init(PyObject *self, PyObject *args, PyObject *kwds) {
	GHObject *obj=(GHObject *)self;
	GeneralizedHalton *gh=NULL;
	Py_ssize_t nargs;
	PyObject *a0, *a1;
	unsigned long dim, seed;
	Py_ssize_t sdim;

	if (kwds && PyObject_Length(kwds)>0) {
		PyErr_SetString(PyExc_TypeError, "Keyword arguments are not supported.");
		return -1;
	}

	nargs=PyTuple_Size(args);
	if (nargs<1 || nargs>2) {
		PyErr_SetString(PyExc_TypeError, "Expected (dim), (dim, seed), or (scrambling).");
		return -1;
	}
	a0=PyTuple_GetItem(args, 0);

	try {
		if (nargs==1 && !PyLong_Check(a0)) {
			if (!checkScrambling(a0, 0, &sdim))
				return -1;
			gh=new GeneralizedHalton(a0);
		} else {
			dim=PyLong_AsUnsignedLong(a0);
			if (PyErr_Occurred())
				return -1;
			if (!checkDim(dim))
				return -1;
			sdim=(Py_ssize_t)dim;
			if (nargs==1) {
				gh=new GeneralizedHalton(dim);
			} else {
				a1=PyTuple_GetItem(args, 1);
				seed=PyLong_AsUnsignedLong(a1);
				if (PyErr_Occurred())
					return -1;
				gh=new GeneralizedHalton(dim, seed);
			}
		}
	} catch (...) {
		delete gh;
		return setCxxError();
	}

	delete obj->gh;
	obj->gh=gh;
	obj->dim=sdim;
	return 0;
}

static void GH_dealloc(PyObject *self) {
	PyTypeObject *tp=Py_TYPE(self);
	freefunc tpFree=(freefunc)PyType_GetSlot(tp, Py_tp_free);
	delete ((GHObject *)self)->gh;
	((GHObject *)self)->gh=NULL;
	tpFree(self);
	Py_DECREF(tp);
}

static PyObject *GH_get(PyObject *self, PyObject *args) {
	GeneralizedHalton *gh=getGH(self);
	PyObject *countObj=NULL;
	unsigned long count=1;

	if (!gh)
		return NULL;
	if (!PyArg_ParseTuple(args, "|O:get", &countObj))
		return NULL;
	if (countObj) {
		count=PyLong_AsUnsignedLong(countObj);
		if (PyErr_Occurred())
			return NULL;
	}
	try {
		return gh->get(count);
	} catch (...) {
		setCxxError();
		return NULL;
	}
}

static PyObject *GH_reset(PyObject *self, PyObject *args) {
	GeneralizedHalton *gh=getGH(self);
	if (!gh)
		return NULL;
	try {
		gh->reset();
	} catch (...) {
		setCxxError();
		return NULL;
	}
	Py_RETURN_NONE;
}

static PyObject *GH_seed(PyObject *self, PyObject *args) {
	GeneralizedHalton *gh=getGH(self);
	PyObject *arg=NULL;
	unsigned long seed;

	if (!gh)
		return NULL;
	if (!PyArg_ParseTuple(args, "|O:seed", &arg))
		return NULL;

	try {
		if (!arg || arg==Py_None) {
			gh->seed((PyObject *)NULL);
		} else if (PyLong_Check(arg)) {
			seed=PyLong_AsUnsignedLong(arg);
			if (PyErr_Occurred())
				return NULL;
			gh->seed(seed);
		} else {
			if (!checkScrambling(arg, ((GHObject *)self)->dim, NULL))
				return NULL;
			gh->seed(arg);
		}
	} catch (...) {
		setCxxError();
		return NULL;
	}
	Py_RETURN_NONE;
}

static PyMethodDef GH_methods[] = {
	{"get", GH_get, METH_VARARGS,
		"get(count=1)\n\nReturns the next *count* points as a list of lists."},
	{"reset", GH_reset, METH_NOARGS,
		"reset()\n\nResets the generator. The next point is the first point of the sequence."},
	{"seed", GH_seed, METH_VARARGS,
		"seed(arg=None)\n\nResets the generator and sets new scrambling. *arg* is an integer seed, "
		"a scrambling (sequence of permutations), or None (seed from current time)."},
	{NULL, NULL, 0, NULL}
};

static PyMemberDef GH_members[] = {
	{"dim", T_PYSSIZET, offsetof(GHObject, dim), READONLY, "Dimension of the generator."},
	{NULL, 0, 0, 0, NULL}
};

static PyType_Slot GH_slots[] = {
	{Py_tp_doc, (void *)
		"GeneralizedHalton(dim)\n"
		"GeneralizedHalton(dim, seed)\n"
		"GeneralizedHalton(scrambling)\n\n"
		"Generalized (scrambled) Halton sequence generator. With *dim* only the scrambling "
		"is random and seeded from the current time. With *dim* and *seed* the random "
		"scrambling is seeded from *seed*. *scrambling* is a sequence of permutations, "
		"one per dimension; the i-th permutation must have PRIMES[i] members."},
	{Py_tp_new, (void *)PyType_GenericNew},
	{Py_tp_init, (void *)GH_init},
	{Py_tp_dealloc, (void *)GH_dealloc},
	{Py_tp_methods, GH_methods},
	{Py_tp_members, GH_members},
	{0, NULL}
};

static PyType_Spec GH_spec = {
	"pyopus.misc._ghalton.GeneralizedHalton",
	sizeof(GHObject),
	0,
	Py_TPFLAGS_DEFAULT | Py_TPFLAGS_BASETYPE,
	GH_slots
};

static struct PyModuleDef module = {
	PyModuleDef_HEAD_INIT,
	"_ghalton",
	"Generalized Halton sequence generator.\n",
	-1,
	NULL,
	NULL,
	NULL,
	NULL,
	NULL
};

PyMODINIT_FUNC PyInit__ghalton(void) {
	PyObject *m=PyModule_Create(&module);
	if (!m)
		return NULL;

	GHType=PyType_FromSpec(&GH_spec);
	if (!GHType || PyModule_AddObjectRef(m, "GeneralizedHalton", GHType)<0 ||
	    PyModule_AddIntConstant(m, "MAX_DIMENSION", HALTON_MAX_DIMENSION)<0) {
		Py_XDECREF(GHType);
		Py_DECREF(m);
		return NULL;
	}

	return m;
}
