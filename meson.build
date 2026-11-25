project('pyopus', 'c', 'cpp',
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
m_dep = cc.find_library('m', required: false)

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
# FORTRAN code translated by f2c and libf2c
#

# Old C code: keep pre-C23 semantics (unprototyped declarations) and do not
# let newer compilers (clang >= 16, gcc >= 14) turn legacy constructs into errors.
f2c_c_args = cc.get_supported_arguments(
  '-Wno-error=implicit-function-declaration',
  '-Wno-error=implicit-int',
  '-Wno-error=int-conversion',
  '-Wno-error=incompatible-pointer-types',
  '-Wno-error=incompatible-function-pointer-types',
  '-Wno-error=return-mismatch',
)
f2c_override_options = ['warning_level=0']
if cc.get_argument_syntax() != 'msvc'
  f2c_override_options += ['c_std=gnu17']
endif

subdir('src/libf2c')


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

# Modules built from f2c output (the .c files are pregenerated from the .f
# files with the f2c version matching the included libf2c)
f2c_ext_kwargs = ext_kwargs + {
  'dependencies': [np_dep, f2c_dep],
  'override_options': f2c_override_options,
}

py.extension_module('_mwbm',
  'src/mwbm/mwbm.c', 'src/mwbm/dfovec.c', 'src/mwbm/dfoxs.c',
  c_args: platform_args + f2c_c_args,
  subdir: 'pyopus/problems',
  kwargs: f2c_ext_kwargs,
)

py.extension_module('_lvu',
  'src/lvu/lvu.c', 'src/lvu/test28.c',
  c_args: platform_args + f2c_c_args,
  subdir: 'pyopus/problems',
  kwargs: f2c_ext_kwargs,
)

py.extension_module('_lvns',
  'src/lvns/lvns.c', 'src/lvns/lvlcmm.c', 'src/lvns/lvumm.c', 'src/lvns/lvuns.c',
  c_args: platform_args + f2c_c_args,
  subdir: 'pyopus/problems',
  kwargs: f2c_ext_kwargs,
)

py.extension_module('_karmitsa',
  'src/karmitsa/karmitsa.c', 'src/karmitsa/tnsboc.c', 'src/karmitsa/tnsiec.c', 'src/karmitsa/tnsunc.c',
  c_args: platform_args + f2c_c_args,
  subdir: 'pyopus/problems',
  kwargs: f2c_ext_kwargs,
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
