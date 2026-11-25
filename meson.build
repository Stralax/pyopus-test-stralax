project('pyopus', 'c', 'cpp', 'fortran',
  version: run_command('buildtools/version.py', check: true).stdout().strip(),
  license: 'AGPL-3.0-or-later',
  meson_version: '>= 1.5.0',
  default_options: [
    'buildtype=release',
    'b_ndebug=if-release',
    'warning_level=1',
  ],
)

fs = import('fs')
py = import('python').find_installation(pure: false)

# numpy headers of the Python we build for. dependency('numpy') is not used
# because it prefers pkg-config, which finds the system numpy (e.g. Debian's
# python3-numpy-dev) instead of the numpy in the virtual environment.
incdir_numpy = run_command(py, '-c', 'import numpy; print(numpy.get_include())',
  check: true).stdout().strip()
np_dep = declare_dependency(include_directories: include_directories(incdir_numpy))
message('numpy include directory: ' + incdir_numpy)

cc = meson.get_compiler('c')
fc = meson.get_compiler('fortran')

# The FORTRAN test problems require gfortran (Linux, macOS, and MinGW under
# Windows). The C wrappers assume its default 4-byte INTEGER (src/fortran_types.h).
if fc.get_id() != 'gcc'
  error('gfortran is required for building the FORTRAN test problems, found ' + fc.get_id())
endif

# Reconfigure (and thus recompute the version) after every commit/checkout.
# meson tracks files read with fs.read() as configuration dependencies.
if fs.is_file('.git/logs/HEAD')
  fs.read('.git/logs/HEAD')
endif

# Source distributions get a VERSION file (git is not available there)
meson.add_dist_script('buildtools/version.py', '--dist')


#
# Platform and Python API settings
#

# LINUX means "not Windows" (Linux, macOS) in the C sources
if host_machine.system() == 'windows'
  platform_args = ['-DWINDOWS']
else
  platform_args = ['-DLINUX']
endif

# Extensions use the limited API (abi3 wheels) except on free-threaded Python
# where the limited API is not available before Python 3.15. Building with
# meson-python on free-threaded Python requires
#   -Csetup-args=-Dpython.allow_limited_api=false
# (see INSTALL.md).
freethreaded = py.get_variable('Py_GIL_DISABLED', 0).to_string() == '1'
ext_kwargs = {
  'install': true,
  'dependencies': [np_dep],
}
if freethreaded
  message('Free-threaded Python: building extensions without the limited API')
else
  ext_kwargs += {'limited_api': '3.10'}
endif


#
# Static linking of compiler runtime libraries
#

# Under Windows (MinGW) the binary modules may depend only on DLLs that come
# with Windows (KERNEL32, UCRT) and python3.dll. The runtime libraries of
# gcc, g++ (libstdc++) and the winpthread library are linked statically.
# --whole-archive is needed because libstdc++ and libgfortran reference
# winpthread after it appears on the command line. Not using -static because
# it makes the linker ignore import libraries (e.g. the one for python3.dll).
if host_machine.system() == 'windows' and cc.get_id() == 'gcc'
  ext_kwargs += {'link_args': [
    '-static-libgcc', '-static-libstdc++',
    '-Wl,-Bstatic,--whole-archive', '-lwinpthread', '-Wl,--no-whole-archive,-Bdynamic',
  ]}
elif host_machine.system() == 'windows'
  error('Under Windows PyOPUS must be built with MinGW-w64 gcc (see INSTALL.md)')
endif


#
# FORTRAN code (test problems)
#

# Legacy FORTRAN 77 code: local variables are static (SAVE) as they were
# in the f2c translation. Warnings are suppressed (third party code).
fortran_args = fc.get_supported_arguments('-fno-automatic', '-std=legacy', '-w')

# The FORTRAN runtime (libgfortran, libquadmath where it exists) is linked
# statically into the binary modules under Windows and macOS. Under Linux
# libgfortran.a of the distributions is not usable in shared objects
# (relocations against thread local storage) so it is linked dynamically.
# auditwheel copies the shared FORTRAN runtime into the wheel.
if host_machine.system() == 'linux'
  fortran_link_args = []
else
  fortran_link_args = fc.get_supported_link_arguments(
    '-static-libgfortran',
    '-static-libquadmath',
  )
endif


#
# Extension modules
#

py.extension_module('_rawfile',
  'src/rawfile/rawfile.c',
  c_args: platform_args,
  subdir: 'pyopus/simulator',
  kwargs: ext_kwargs,
)

py.extension_module('_hspice_read',
  'src/hspicefile/hspice_read.c',
  c_args: platform_args,
  subdir: 'pyopus/simulator',
  kwargs: ext_kwargs,
)

py.extension_module('_ghalton',
  'src/ghalton/ghaltonmodule.cpp', 'src/ghalton/Halton.cpp',
  cpp_args: platform_args,
  subdir: 'pyopus/misc',
  kwargs: ext_kwargs,
)

py.extension_module('_sobol',
  'src/sobol/sobol.c',
  c_args: platform_args,
  subdir: 'pyopus/misc',
  kwargs: ext_kwargs,
)

py.extension_module('_mads',
  'src/mads/mads.c', 'src/mads/mdo.cpp',
  'src/mads/styrene/bb.cpp',
  'src/mads/styrene/burner.cpp',
  'src/mads/styrene/cashflow.cpp',
  'src/mads/styrene/chemical.cpp',
  'src/mads/styrene/column.cpp',
  'src/mads/styrene/combrx.cpp',
  'src/mads/styrene/flash.cpp',
  'src/mads/styrene/heatx.cpp',
  'src/mads/styrene/mix.cpp',
  'src/mads/styrene/pfr.cpp',
  'src/mads/styrene/profitability.cpp',
  'src/mads/styrene/pump.cpp',
  'src/mads/styrene/reaction.cpp',
  'src/mads/styrene/servor.cpp',
  'src/mads/styrene/split.cpp',
  'src/mads/styrene/stream.cpp',
  'src/mads/styrene/thermolib.cpp',
  c_args: platform_args,
  cpp_args: platform_args,
  subdir: 'pyopus/problems',
  kwargs: ext_kwargs,
)

py.extension_module('_cec13',
  'src/cec13/test_func.cpp', 'src/cec13/cec13.cpp',
  cpp_args: platform_args,
  subdir: 'pyopus/problems',
  kwargs: ext_kwargs,
)

# Modules with FORTRAN code (C wrapper + FORTRAN sources). They must be linked
# by gfortran because gcc (meson's default choice) ignores -static-libgfortran.
fortran_ext_kwargs = ext_kwargs + {
  'link_language': 'fortran',
  'link_args': ext_kwargs.get('link_args', []) + fortran_link_args,
}

py.extension_module('_mwbm',
  'src/mwbm/mwbm.c', 'src/mwbm/dfovec.f', 'src/mwbm/dfoxs.f',
  c_args: platform_args,
  fortran_args: fortran_args,
  subdir: 'pyopus/problems',
  kwargs: fortran_ext_kwargs,
)

py.extension_module('_lvu',
  'src/lvu/lvu.c', 'src/lvu/test28.f',
  c_args: platform_args,
  fortran_args: fortran_args,
  subdir: 'pyopus/problems',
  kwargs: fortran_ext_kwargs,
)

py.extension_module('_lvns',
  'src/lvns/lvns.c', 'src/lvns/lvlcmm.f', 'src/lvns/lvumm.f', 'src/lvns/lvuns.f',
  c_args: platform_args,
  fortran_args: fortran_args,
  subdir: 'pyopus/problems',
  kwargs: fortran_ext_kwargs,
)

py.extension_module('_karmitsa',
  'src/karmitsa/karmitsa.c', 'src/karmitsa/tnsboc.f', 'src/karmitsa/tnsiec.f', 'src/karmitsa/tnsunc.f',
  c_args: platform_args,
  fortran_args: fortran_args,
  subdir: 'pyopus/problems',
  kwargs: fortran_ext_kwargs,
)


#
# Pure Python package
#

# Exclude patterns (fnmatch, see buildtools/excludes.py). A pattern with / is
# matched against the path relative to pyopus/, otherwise against the name.
# The lists are computed at configure time; reconfigure after adding files
# that match these patterns (see INSTALL.md).
exclude_file_patterns = [
  '*~', '*.pyc', '*.pyo', '*.so', '*.pyd', '*.o', '*.obj', '*.lib', '*.a',
  '_version.py',        # generated, installed below
]
exclude_dir_patterns = [
  '__pycache__',
  'gui/resources',      # icon sources, compiled into gui/resources.py
  'gui/obsolete',
]

excludes_script = files('buildtools/excludes.py')
out = run_command(py, excludes_script, 'files', meson.current_source_dir() / 'pyopus',
  exclude_file_patterns, check: true).stdout().strip()
exclude_files = out == '' ? [] : out.split('\n')
out = run_command(py, excludes_script, 'dirs', meson.current_source_dir() / 'pyopus',
  exclude_dir_patterns, check: true).stdout().strip()
exclude_dirs = out == '' ? [] : out.split('\n')

install_subdir('pyopus',
  install_dir: py.get_install_dir(),
  exclude_files: exclude_files,
  exclude_directories: exclude_dirs,
)

configure_file(
  input: 'buildtools/_version.py.in',
  output: '_version.py',
  configuration: {'VERSION': meson.project_version()},
  install: true,
  install_dir: py.get_install_dir() / 'pyopus',
)
