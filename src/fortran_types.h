/* C types matching the FORTRAN types used by the test problem sources
   (mwbm, lvu, lvns, karmitsa). gfortran default INTEGER is 4 bytes
   (do not build with -fdefault-integer-8). */
#ifndef FORTRAN_TYPES_H
#define FORTRAN_TYPES_H

#include <stdint.h>

typedef int32_t fint;   /* INTEGER */
typedef double  freal;  /* REAL*8, DOUBLE PRECISION */

#endif
