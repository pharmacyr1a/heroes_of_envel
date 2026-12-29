from os.path import join

from pythonforandroid.recipe import CompiledComponentsPythonRecipe
from pythonforandroid.toolchain import current_directory


class Pygame26Recipe(CompiledComponentsPythonRecipe):
    """
    Modern SDL2-based pygame 2.6.1 recipe for Python 3.11+ on Android & Android TV.
    Patches Setup.Android.SDL2.in to include SIMD blitter stubs (required by surface.c on ARM)
    and links cleanly against p4a's SDL2, SDL2_image, SDL2_mixer, SDL2_ttf, png, and jpeg.
    """

    version = "2.6.1"
    # PyPI sdist ships pre-generated Cython .c files (src_c/_sdl2/*.c & src_c/pypm.c) so hostpython3 doesn't need Cython 3!
    url = "https://files.pythonhosted.org/packages/49/cc/08bba60f00541f62aaa252ce0cfbd60aebd04616c0b9574f755b583e45ae/pygame-{version}.tar.gz"

    site_packages_name = "pygame"
    name = "pygame"

    depends = ["sdl2", "sdl2_image", "sdl2_mixer", "sdl2_ttf", "setuptools", "jpeg", "png"]
    call_hostpython_via_targetpython = False
    install_in_hostpython = False

    def prebuild_arch(self, arch):
        super().prebuild_arch(arch)
        with current_directory(self.get_build_dir(arch.arch)):
            setup_template = open(join("buildconfig", "Setup.Android.SDL2.in"), "r", encoding="utf-8").read()
            env = self.get_recipe_env(arch)
            env["ANDROID_ROOT"] = join(self.ctx.ndk.sysroot, "usr")

            png = self.get_recipe("png", self.ctx)
            png_lib_dir = join(png.get_build_dir(arch.arch), ".libs")
            png_inc_dir = png.get_build_dir(arch)

            jpeg = self.get_recipe("jpeg", self.ctx)
            jpeg_inc_dir = jpeg_lib_dir = jpeg.get_build_dir(arch.arch)

            sdl_mixer_includes = ""
            sdl2_mixer_recipe = self.get_recipe("sdl2_mixer", self.ctx)
            for include_dir in sdl2_mixer_recipe.get_include_dirs(arch):
                sdl_mixer_includes += f"-I{include_dir} "

            sdl2_image_includes = ""
            sdl2_image_recipe = self.get_recipe("sdl2_image", self.ctx)
            for include_dir in sdl2_image_recipe.get_include_dirs(arch):
                sdl2_image_includes += f"-I{include_dir} "

            setup_file = setup_template.format(
                sdl_includes=(
                    " -I" + join(self.ctx.bootstrap.build_dir, "jni", "SDL", "include")
                    + " -L" + join(self.ctx.bootstrap.build_dir, "libs", str(arch))
                    + " -L" + png_lib_dir
                    + " -L" + jpeg_lib_dir
                    + " -L" + arch.ndk_lib_dir_versioned
                ),
                sdl_ttf_includes="-I" + join(self.ctx.bootstrap.build_dir, "jni", "SDL2_ttf"),
                sdl_image_includes=sdl2_image_includes,
                sdl_mixer_includes=sdl_mixer_includes,
                jpeg_includes="-I" + jpeg_inc_dir,
                png_includes="-I" + png_inc_dir,
                freetype_includes="",
            )
            # Ensure SIMD blitter stubs are compiled into surface.so (avoids missing pg_has_avx2 on ARM64/ARMv7!)
            old_surface_line = "surface src_c/surface.c src_c/alphablit.c src_c/surface_fill.c"
            new_surface_line = (
                "surface src_c/simd_blitters_sse2.c src_c/simd_blitters_avx2.c "
                "src_c/surface.c src_c/alphablit.c src_c/surface_fill.c"
            )
            if old_surface_line in setup_file:
                setup_file = setup_file.replace(old_surface_line, new_surface_line)

            with open("Setup", "w", encoding="utf-8") as f:
                f.write(setup_file)

    def get_recipe_env(self, arch):
        env = super().get_recipe_env(arch)
        env["USE_SDL2"] = "1"
        env["PYGAME_CROSS_COMPILE"] = "TRUE"
        env["PYGAME_ANDROID"] = "TRUE"
        # Avoid pygame setup.py adding -Werror on CI runners under NDK clang
        env.pop("CI", None)
        return env


recipe = Pygame26Recipe()
