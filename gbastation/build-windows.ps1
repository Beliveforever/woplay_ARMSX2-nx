param(
    [Parameter(Mandatory)][string]$RetroArch,
    [Parameter(Mandatory)][string]$MingwBin,
    [string]$RetroArchLicense,
    [string]$Dependencies = "build-woplay-win/msvcdeps/deps",
    [string]$Output,
    [int]$Jobs = 8
)
# Run in an x64 VS developer shell with the PCSX2 Windows dependencies installed.
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
Set-Location -LiteralPath "$PSScriptRoot/.."
$version = (Get-Content gbastation/module.json -Raw | ConvertFrom-Json).version
$build = "build-woplay-win/clangms"
$native = "build/native-windows"
if (!$Output) { $Output = "$build/armsx2-windows-$version.zip" }
$clang = "$MingwBin/clang-cl.exe"
cmake -S . -B $build -G Ninja -DCMAKE_BUILD_TYPE=Release -DENABLE_QT_UI=OFF -DENABLE_SDL_FRONTEND=OFF -DENABLE_LIBRETRO=ON -DENABLE_TESTS=OFF -DCMAKE_INTERPROCEDURAL_OPTIMIZATION=OFF "-DCMAKE_PREFIX_PATH=$((Resolve-Path -LiteralPath $Dependencies).Path)" "-DCMAKE_C_COMPILER=$clang" "-DCMAKE_CXX_COMPILER=$clang" -DCMAKE_C_COMPILER_TARGET=x86_64-pc-windows-msvc -DCMAKE_CXX_COMPILER_TARGET=x86_64-pc-windows-msvc
cmake --build $build --parallel $Jobs --target pcsx2-libretro
$env:PATH = "$MingwBin;$env:PATH"
cmake -S woplay-sdk/tools/cores/native -B $native -G Ninja -DWOPLAY_PS2_EFFECTS=ON -DCMAKE_BUILD_TYPE=Release "-DCMAKE_POLICY_VERSION_MINIMUM=3.5" "-DCMAKE_C_COMPILER=$MingwBin/cc.exe" "-DCMAKE_CXX_COMPILER=$MingwBin/c++.exe"
cmake --build $native --parallel $Jobs --target armsx2_woplay woplay-desktop
if (!$RetroArchLicense) { $RetroArchLicense = "$RetroArch/COPYING" }
py -3 -B woplay-sdk/tools/cores/native/windows_package.py . "$native/woplay-desktop.exe" $Output --bin $MingwBin --core "$build/pcsx2-libretro/armsx2_libretro.dll" --retroarch $RetroArch --retroarch-license $RetroArchLicense --dependency-dir "$Dependencies/bin"
