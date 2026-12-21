# PyInstaller: the program folder (installer/windows-app/3). Run by build.sh
# in the copy of the repository; a folder and not one file, which would
# unpack itself on every start.
#
# Two programs share the folder: mocap-writer.exe, and check.exe, which
# build.sh runs on it and then removes.
import os
import sys

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

src = os.path.dirname(SPECPATH)
contracts = [
    os.path.join(src, "third_party", "mocap-contracts"),
    os.path.join(src, "third_party", "mocap-contracts", "gen", "python"),
]
sys.path[:0] = contracts

# read by path from misc.progPath, which in the bundle is its data folder
datas = [
    (os.path.join(src, "version.txt"), "."),
    (os.path.join(src, "LICENSE"), "."),
    (os.path.join(src, "licenses"), "licenses"),
    (os.path.join(src, "dictionaries"), "dictionaries"),
    (os.path.join(src, "trelby", "locales"), "trelby/locales"),
    (os.path.join(src, "trelby", "resources"), "trelby/resources"),
    (os.path.join(src, "trelby", "pdfprofiles"), "trelby/pdfprofiles"),
] + [
    (os.path.join(src, "trelby", n), "trelby")
    for n in ("dict_en.dat", "names.txt", "sample.fountain", "manual.html")
]
datas += collect_data_files("mocap_contracts")

# harpia's packages import their messages by name
hidden = []
for package in ("mocap_contracts", "harpia_runtime", "harpia_generated"):
    hidden += collect_submodules(package)


def analysis(script):
    return Analysis(
        [script],
        pathex=[src] + contracts,
        datas=datas,
        hiddenimports=hidden,
        excludes=["pytest", "tkinter", "PyInstaller"],
    )


def program(a, name, console):
    return EXE(
        PYZ(a.pure),
        a.scripts,
        exclude_binaries=True,
        name=name,
        icon=os.path.join(src, "writer.ico"),
        console=console,
        upx=False,
    )


writer = analysis(os.path.join(src, "trelby.py"))
check = analysis(os.path.join(src, "windows", "check.py"))

COLLECT(
    program(writer, "mocap-writer", False),
    program(check, "check", True),
    writer.binaries,
    writer.datas,
    check.binaries,
    check.datas,
    name="mocap-writer",
    upx=False,
)
